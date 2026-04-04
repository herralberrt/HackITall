from datetime import datetime, date, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Transaction, HabitStreak, User
from app.services.auth_service import get_current_user

router = APIRouter()


def update_streak(user: User, db: Session) -> HabitStreak:
    streak = db.query(HabitStreak).filter(HabitStreak.user_id == user.id).first()
    if not streak:
        streak = HabitStreak(user_id=user.id)
        db.add(streak)

    today = date.today()
    now = datetime.now()

    monthly_txs = db.query(Transaction).filter(
        Transaction.user_id == user.id,
        Transaction.is_pending == False,
    ).all()

    today_spent = sum(
        t.amount for t in monthly_txs
        if t.date.date() == today
    )

    month_spent = sum(
        t.amount for t in monthly_txs
        if t.date.month == now.month and t.date.year == now.year
    )

    days_elapsed = today.day
    daily_budget = user.monthly_budget / 30
    on_budget_today = today_spent <= daily_budget * 1.2

    last_date = streak.last_check_date.date() if streak.last_check_date else None

    if last_date != today:
        if on_budget_today:
            if last_date and (today - last_date).days == 1:
                streak.current_streak += 1
            else:
                streak.current_streak = 1
            streak.total_days_on_budget += 1
        else:
            streak.current_streak = 0

        streak.last_check_date = datetime.now(timezone.utc)
        streak.longest_streak = max(streak.longest_streak, streak.current_streak)
        db.commit()

    return streak


@router.get("/")
def get_habit_streak(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    streak = update_streak(current_user, db)

    milestones = [3, 7, 14, 30, 60, 100]
    next_milestone = next((m for m in milestones if m > streak.current_streak), None)

    return {
        "current_streak": streak.current_streak,
        "longest_streak": streak.longest_streak,
        "total_days_on_budget": streak.total_days_on_budget,
        "next_milestone": next_milestone,
        "days_to_milestone": (next_milestone - streak.current_streak) if next_milestone else 0,
    }
