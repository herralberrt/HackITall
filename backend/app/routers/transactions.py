from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.models.models import Transaction, CategoryType, MoodType, User, BudgetCategory
from app.services.auth_service import get_current_user
from app.ml.analyzer import categorize_transaction

router = APIRouter()

TEMPTATION_BUNDLING_RATE = 0.15  # 15% din cheltuiala neplanificata -> economii
ENFORCER_THRESHOLD = 50.0  # RON prag pentru 24h enforcer


class TransactionCreate(BaseModel):
    amount: float
    description: str
    category: Optional[CategoryType] = None
    mood: Optional[MoodType] = None
    is_planned: bool = True
    force_now: bool = False  # bypass 24h enforcer


class TransactionOut(BaseModel):
    id: int
    amount: float
    description: str
    category: str
    date: datetime
    mood: Optional[str]
    is_planned: bool
    is_pending: bool
    bundled_savings: float

    class Config:
        from_attributes = True


@router.post("/", response_model=dict)
def create_transaction(
    data: TransactionCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    category = data.category or CategoryType(categorize_transaction(data.description))

    is_pending = False
    pending_until = None

    # 24h Enforcer: aplica pentru cheltuieli neplanificate > prag
    if not data.is_planned and data.amount > ENFORCER_THRESHOLD and not data.force_now:
        is_pending = True
        pending_until = datetime.now(timezone.utc) + timedelta(hours=24)

    # Temptation Bundling: pentru cheltuieli neplanificate, auto-save 15%
    bundled_savings = 0.0
    if not data.is_planned and not is_pending:
        bundled_savings = round(data.amount * TEMPTATION_BUNDLING_RATE, 2)

    transaction = Transaction(
        user_id=current_user.id,
        amount=data.amount,
        description=data.description,
        category=category,
        mood=data.mood,
        is_planned=data.is_planned,
        is_pending=is_pending,
        pending_until=pending_until,
        bundled_savings=bundled_savings,
    )
    db.add(transaction)
    db.commit()
    db.refresh(transaction)

    if is_pending:
        return {
            "status": "pending",
            "message": f"Cheltuiala a fost înregistrată în așteptare. Vei fi întrebat mâine dacă mai vrei să o confirmi.",
            "pending_until": pending_until.isoformat(),
            "transaction_id": transaction.id,
        }

    return {
        "status": "created",
        "transaction": TransactionOut.model_validate(transaction),
        "bundled_savings": bundled_savings,
        "message": f"Economii auto-adăugate: {bundled_savings} RON (Temptation Bundling)" if bundled_savings > 0 else None,
    }


@router.get("/", response_model=list[TransactionOut])
def get_transactions(
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    return (
        db.query(Transaction)
        .filter(Transaction.user_id == current_user.id, Transaction.is_pending == False)
        .order_by(Transaction.date.desc())
        .limit(limit)
        .all()
    )


@router.get("/pending", response_model=list[TransactionOut])
def get_pending_transactions(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now(timezone.utc)
    return (
        db.query(Transaction)
        .filter(
            Transaction.user_id == current_user.id,
            Transaction.is_pending == True,
            Transaction.pending_until <= now,
        )
        .all()
    )


@router.post("/{transaction_id}/confirm")
def confirm_pending(
    transaction_id: int,
    confirm: bool,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    tx = db.query(Transaction).filter(
        Transaction.id == transaction_id,
        Transaction.user_id == current_user.id,
    ).first()
    if not tx:
        raise HTTPException(status_code=404, detail="Transaction not found")

    if confirm:
        tx.is_pending = False
        tx.bundled_savings = round(tx.amount * TEMPTATION_BUNDLING_RATE, 2)
        db.commit()
        return {"status": "confirmed", "bundled_savings": tx.bundled_savings}
    else:
        db.delete(tx)
        db.commit()
        return {"status": "cancelled", "message": "Ai economisit " + str(tx.amount) + " RON!"}


@router.get("/summary")
def get_summary(
    month: Optional[int] = None,
    year: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now()
    month = month or now.month
    year = year or now.year

    transactions = (
        db.query(Transaction)
        .filter(
            Transaction.user_id == current_user.id,
            Transaction.is_pending == False,
        )
        .all()
    )

    filtered = [
        t for t in transactions
        if t.date.month == month and t.date.year == year
    ]

    total_spent = sum(t.amount for t in filtered)
    total_bundled = sum(t.bundled_savings for t in filtered)

    by_category = {}
    for t in filtered:
        cat = t.category.value if t.category else "other"
        by_category[cat] = by_category.get(cat, 0) + t.amount

    budget_limits = db.query(BudgetCategory).filter(
        BudgetCategory.user_id == current_user.id,
        BudgetCategory.month == month,
        BudgetCategory.year == year,
    ).all()
    limits_map = {b.category.value: b.limit for b in budget_limits}

    return {
        "month": month,
        "year": year,
        "total_spent": round(total_spent, 2),
        "monthly_budget": current_user.monthly_budget,
        "remaining": round(current_user.monthly_budget - total_spent, 2),
        "total_bundled_savings": round(total_bundled, 2),
        "by_category": {k: round(v, 2) for k, v in by_category.items()},
        "category_limits": limits_map,
    }
