from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel

from app.database import get_db
from app.models.models import Transaction, CategoryType, MoodType, User, BudgetCategory
from app.services.auth_service import get_current_user
from app.ml.models import categorize_transaction

router = APIRouter()

# Progressive impulse tax rates based on user strict_level (1-5)
STRICT_LEVEL_RATES = {1: 0.05, 2: 0.10, 3: 0.15, 4: 0.20, 5: 0.25}
ENFORCER_THRESHOLD = 50.0  # RON prag pentru 24h enforcer


class TransactionCreate(BaseModel):
    amount: float
    description: str
    category: Optional[CategoryType] = None
    mood: Optional[MoodType] = None
    is_planned: bool = True
    force_now: bool = False  # bypass 24h enforcer
    is_recurring: bool = False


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
    is_recurring: bool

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

    # Progressive Impulse Tax: rata depinde de strict_level-ul userului
    bundled_savings = 0.0
    tax_rate = STRICT_LEVEL_RATES.get(current_user.strict_level, 0.15)
    if not data.is_planned and not is_pending:
        bundled_savings = round(data.amount * tax_rate, 2)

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
        is_recurring=data.is_recurring,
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
        "tax_rate_pct": int(tax_rate * 100),
        "message": f"Paylo a rezervat {bundled_savings} RON ({int(tax_rate*100)}%) din cheltuiala impulsivă spre economii." if bundled_savings > 0 else None,
    }


@router.get("/", response_model=list[TransactionOut])
def get_transactions(
    limit: int = 50,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now()
    return (
        db.query(Transaction)
        .filter(
            Transaction.user_id == current_user.id,
            Transaction.is_pending == False,
            Transaction.date <= now,
        )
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
        tax_rate = STRICT_LEVEL_RATES.get(current_user.strict_level, 0.15)
        tx.bundled_savings = round(tx.amount * tax_rate, 2)
        db.commit()
        return {"status": "confirmed", "bundled_savings": tx.bundled_savings, "tax_rate_pct": int(tax_rate * 100)}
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
            Transaction.date <= datetime(now.year, now.month, now.day, 23, 59, 59),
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
