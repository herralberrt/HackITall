from datetime import datetime, date
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Transaction, MoodType, WellbeingScore, HabitStreak, MoodLog, User
from app.services.auth_service import get_current_user
from app.ml.models import compute_wellbeing_score, detect_spending_triggers

router = APIRouter()


@router.get("/score")
def get_wellbeing_score(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now()
    transactions = db.query(Transaction).filter(
        Transaction.user_id == current_user.id,
        Transaction.is_pending == False,
        Transaction.date <= now,
    ).all()

    monthly = [t for t in transactions if t.date.month == now.month and t.date.year == now.year]
    total_spent = sum(t.amount for t in monthly)
    total_bundled = sum(t.bundled_savings for t in monthly)

    mood_logs = db.query(MoodLog).filter(MoodLog.user_id == current_user.id).all()
    mood_map = {"terrible": 1, "bad": 2, "neutral": 3, "good": 4, "great": 5}
    recent_moods = [mood_map.get(m.mood.value, 3) for m in mood_logs[-7:]]
    mood_avg = sum(recent_moods) / len(recent_moods) if recent_moods else 3.0

    streak = db.query(HabitStreak).filter(HabitStreak.user_id == current_user.id).first()
    current_streak = streak.current_streak if streak else 0

    result = compute_wellbeing_score(
        total_spent=total_spent,
        monthly_budget=current_user.monthly_budget,
        savings_goal=current_user.savings_goal,
        actual_savings=total_bundled,
        current_streak=current_streak,
        mood_avg=mood_avg,
    )

    # Save today's score
    today_score = WellbeingScore(
        user_id=current_user.id,
        score=result["score"],
        budget_adherence=result["budget_adherence"],
        savings_progress=result["savings_progress"],
        streak_bonus=result["streak_bonus"],
        mood_factor=result["mood_factor"],
    )
    db.add(today_score)
    db.commit()

    level = "excelent" if result["score"] >= 80 else "bun" if result["score"] >= 60 else "moderat" if result["score"] >= 40 else "risc"
    color = "#22c55e" if result["score"] >= 80 else "#f97316" if result["score"] >= 60 else "#eab308" if result["score"] >= 40 else "#ef4444"

    return {**result, "level": level, "color": color, "streak": current_streak}


@router.get("/history")
def get_score_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    scores = db.query(WellbeingScore).filter(
        WellbeingScore.user_id == current_user.id
    ).order_by(WellbeingScore.date.desc()).limit(30).all()

    return [
        {
            "date": s.date.strftime("%d %b"),
            "score": s.score,
        }
        for s in reversed(scores)
    ]


@router.get("/triggers")
def get_spending_triggers(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    transactions = db.query(Transaction).filter(
        Transaction.user_id == current_user.id,
        Transaction.is_pending == False,
        Transaction.date <= datetime.now(),
    ).order_by(Transaction.date.desc()).limit(60).all()

    tx_list = [
        {
            "amount": t.amount,
            "date": t.date,
            "mood": t.mood.value if t.mood else None,
            "is_planned": t.is_planned,
            "category": t.category.value if t.category else "other",
        }
        for t in transactions
    ]

    return detect_spending_triggers(tx_list)


@router.post("/mood")
def log_mood(
    mood: MoodType,
    note: str = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    mood_log = MoodLog(user_id=current_user.id, mood=mood, note=note)
    db.add(mood_log)
    db.commit()
    return {"message": "Mood înregistrat", "mood": mood}
