from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from datetime import datetime

from app.database import get_db
from app.models.models import BudgetCategory, BudgetChangeLog, CategoryType, User
from app.services.auth_service import get_current_user

router = APIRouter()


class BudgetCategoryCreate(BaseModel):
    category: CategoryType
    limit: float
    month: Optional[int] = None
    year: Optional[int] = None


def _log_change(db: Session, user_id: int, field: str, old_value: float, new_value: float):
    if old_value == new_value:
        return
    log = BudgetChangeLog(
        user_id=user_id,
        field=field,
        old_value=old_value,
        new_value=new_value,
        direction="increase" if new_value > old_value else "decrease",
    )
    db.add(log)


@router.post("/")
def set_budget_category(
    data: BudgetCategoryCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now()
    month = data.month or now.month
    year = data.year or now.year

    existing = db.query(BudgetCategory).filter(
        BudgetCategory.user_id == current_user.id,
        BudgetCategory.category == data.category,
        BudgetCategory.month == month,
        BudgetCategory.year == year,
    ).first()

    if existing:
        _log_change(db, current_user.id, data.category.value, existing.limit, data.limit)
        existing.limit = data.limit
        db.commit()
        return {"message": "Limită actualizată"}

    _log_change(db, current_user.id, data.category.value, 0.0, data.limit)
    budget_cat = BudgetCategory(
        user_id=current_user.id,
        category=data.category,
        limit=data.limit,
        month=month,
        year=year,
    )
    db.add(budget_cat)
    db.commit()
    return {"message": "Limită setată"}


@router.get("/")
def get_budget_categories(
    month: Optional[int] = None,
    year: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now()
    month = month or now.month
    year = year or now.year

    categories = db.query(BudgetCategory).filter(
        BudgetCategory.user_id == current_user.id,
        BudgetCategory.month == month,
        BudgetCategory.year == year,
    ).all()

    return [
        {"category": c.category.value, "limit": c.limit}
        for c in categories
    ]


@router.get("/history")
def get_budget_history(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Returns per-field counts of increases and decreases."""
    logs = db.query(BudgetChangeLog).filter(
        BudgetChangeLog.user_id == current_user.id
    ).all()

    summary: dict[str, dict] = {}
    for log in logs:
        if log.field not in summary:
            summary[log.field] = {"increases": 0, "decreases": 0}
        if log.direction == "increase":
            summary[log.field]["increases"] += 1
        else:
            summary[log.field]["decreases"] += 1

    return summary
