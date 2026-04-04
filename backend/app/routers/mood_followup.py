from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import func
from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timedelta, timezone

from app.database import get_db
from app.models.models import PurchaseMood, PurchaseMoodType, Transaction, User
from app.services.auth_service import get_current_user

router = APIRouter()

FOLLOWUP_THRESHOLD = 100.0   # RON — doar cheltuieli > 100 RON primesc follow-up
FOLLOWUP_DAYS = 60            # 2 luni

MOOD_LABELS = {
    "very_happy": "Foarte Fericit 😄",
    "happy": "Fericit 🙂",
    "satisfied": "Satisfăcut 😐",
    "disappointed": "Dezamăgit 😕",
    "very_disappointed": "Foarte Dezamăgit 😞",
}

REGRET_MOODS = {"disappointed", "very_disappointed"}
POSITIVE_MOODS = {"very_happy", "happy"}


class MoodLogRequest(BaseModel):
    transaction_id: int
    mood: str  # very_happy | happy | satisfied | disappointed | very_disappointed


class FollowupMoodRequest(BaseModel):
    mood: str


@router.post("/log")
def log_purchase_mood(
    payload: MoodLogRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Înregistrează mood-ul imediat după o cumpărătură."""
    if payload.mood not in PurchaseMoodType.__members__:
        raise HTTPException(status_code=400, detail=f"Mood invalid. Valori acceptate: {list(PurchaseMoodType.__members__.keys())}")

    tx = db.query(Transaction).filter(
        Transaction.id == payload.transaction_id,
        Transaction.user_id == current_user.id,
    ).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Tranzacție negăsită.")

    # Verifică dacă există deja un log pentru această tranzacție
    existing = db.query(PurchaseMood).filter(
        PurchaseMood.transaction_id == payload.transaction_id,
        PurchaseMood.user_id == current_user.id,
    ).first()
    if existing:
        raise HTTPException(status_code=409, detail="Mood-ul pentru această tranzacție a fost deja înregistrat.")

    now = datetime.now(timezone.utc)
    entry = PurchaseMood(
        user_id=current_user.id,
        transaction_id=tx.id,
        transaction_description=tx.description,
        transaction_amount=tx.amount,
        mood_at_purchase=PurchaseMoodType(payload.mood),
        purchased_at=now,
        followup_due_at=now + timedelta(days=FOLLOWUP_DAYS),
    )
    db.add(entry)
    db.commit()
    db.refresh(entry)

    return {
        "id": entry.id,
        "mood_at_purchase": entry.mood_at_purchase,
        "mood_label": MOOD_LABELS[entry.mood_at_purchase],
        "followup_due_at": entry.followup_due_at.isoformat(),
        "message": "Mulțumim! Paylo îți va reaminti în 2 luni să ne spui dacă ești în continuare mulțumit/ă de această achiziție.",
    }


@router.get("/pending")
def get_pending_followups(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Returnează achizițiile care au depășit 2 luni și așteaptă follow-up mood."""
    now = datetime.now(timezone.utc)
    pending = db.query(PurchaseMood).filter(
        PurchaseMood.user_id == current_user.id,
        PurchaseMood.mood_at_followup == None,
        PurchaseMood.followup_due_at <= now,
    ).all()

    return [
        {
            "id": pm.id,
            "transaction_id": pm.transaction_id,
            "description": pm.transaction_description,
            "amount": pm.transaction_amount,
            "mood_at_purchase": pm.mood_at_purchase,
            "mood_at_purchase_label": MOOD_LABELS[pm.mood_at_purchase],
            "purchased_at": pm.purchased_at.isoformat(),
            "followup_due_at": pm.followup_due_at.isoformat(),
        }
        for pm in pending
    ]


@router.post("/{mood_log_id}/followup")
def submit_followup_mood(
    mood_log_id: int,
    payload: FollowupMoodRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Înregistrează mood-ul la 2 luni după cumpărătură."""
    if payload.mood not in PurchaseMoodType.__members__:
        raise HTTPException(status_code=400, detail="Mood invalid.")

    pm = db.query(PurchaseMood).filter(
        PurchaseMood.id == mood_log_id,
        PurchaseMood.user_id == current_user.id,
    ).first()
    if not pm:
        raise HTTPException(status_code=404, detail="Log-ul de mood nu a fost găsit.")
    if pm.mood_at_followup is not None:
        raise HTTPException(status_code=409, detail="Follow-up-ul a fost deja completat.")

    pm.mood_at_followup = PurchaseMoodType(payload.mood)
    pm.followup_completed_at = datetime.now(timezone.utc)
    db.commit()

    # Analiză regret
    purchase_was_positive = pm.mood_at_purchase in (PurchaseMoodType.very_happy, PurchaseMoodType.happy)
    followup_is_regret = pm.mood_at_followup in (PurchaseMoodType.disappointed, PurchaseMoodType.very_disappointed)
    regret_detected = not purchase_was_positive or followup_is_regret

    insight = None
    if followup_is_regret and purchase_was_positive:
        insight = f"Ai fost inițial fericit/ă de '{pm.transaction_description}', dar acum regreți. Acesta e un semn clasic de cumpărătură impulsivă."
    elif followup_is_regret:
        insight = f"Regretul pentru '{pm.transaction_description}' confirmă că a fost o cheltuială nealiniată cu valorile tale."
    elif pm.mood_at_followup in (PurchaseMoodType.very_happy, PurchaseMoodType.happy):
        insight = f"Super! '{pm.transaction_description}' a fost o achiziție care ți-a adus bucurie de durată. 🎉"

    return {
        "mood_at_followup": pm.mood_at_followup,
        "mood_label": MOOD_LABELS[pm.mood_at_followup],
        "regret_detected": regret_detected,
        "insight": insight,
    }


@router.get("/insights")
def get_mood_insights(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Analiză pattern-uri regret/satisfacție pe toate achizițiile înregistrate."""
    all_logs = db.query(PurchaseMood).filter(
        PurchaseMood.user_id == current_user.id,
    ).all()

    if not all_logs:
        return {"message": "Nu există date suficiente pentru analiză.", "logs": []}

    completed = [pm for pm in all_logs if pm.mood_at_followup is not None]
    total_completed = len(completed)

    regret_count = sum(
        1 for pm in completed
        if pm.mood_at_followup in (PurchaseMoodType.disappointed, PurchaseMoodType.very_disappointed)
    )
    happy_count = sum(
        1 for pm in completed
        if pm.mood_at_followup in (PurchaseMoodType.very_happy, PurchaseMoodType.happy)
    )

    regret_rate = round((regret_count / total_completed * 100)) if total_completed else 0
    total_regret_amount = sum(
        pm.transaction_amount for pm in completed
        if pm.mood_at_followup in (PurchaseMoodType.disappointed, PurchaseMoodType.very_disappointed)
    )

    return {
        "total_logged": len(all_logs),
        "total_with_followup": total_completed,
        "regret_count": regret_count,
        "happy_count": happy_count,
        "regret_rate_pct": regret_rate,
        "total_regret_amount": round(total_regret_amount, 2),
        "insight": (
            f"{regret_rate}% din achizițiile tale mari au generat regret după 2 luni — echivalent cu {total_regret_amount:.0f} RON 'risipiți' emoțional."
            if regret_rate > 30 else
            f"Ești un cumpărător conștient — doar {regret_rate}% regret. Continuă!"
        ),
        "logs": [
            {
                "id": pm.id,
                "description": pm.transaction_description,
                "amount": pm.transaction_amount,
                "mood_at_purchase": pm.mood_at_purchase,
                "mood_at_followup": pm.mood_at_followup,
                "purchased_at": pm.purchased_at.isoformat(),
            }
            for pm in all_logs
        ],
    }
