from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional

from app.database import get_db
from app.models.models import Transaction, User, WellbeingScore, HabitStreak
from app.services.auth_service import get_current_user
from app.ml.models import simulate_future

router = APIRouter()


class SimulateRequest(BaseModel):
    months: int = 6
    reduction_pct: float = 0.0
    extra_income: float = 0.0
    extra_expenses: float = 0.0


@router.post("/")
def run_simulation(
    req: SimulateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    from datetime import datetime
    now = datetime.now()

    transactions = db.query(Transaction).filter(
        Transaction.user_id == current_user.id,
        Transaction.is_pending == False,
        Transaction.date <= now,
    ).all()

    last_3_months = [
        t for t in transactions
        if (now.year * 12 + now.month) - (t.date.year * 12 + t.date.month) < 3
    ]

    if last_3_months:
        months_present = len(set((t.date.year, t.date.month) for t in last_3_months))
        monthly_avg = sum(t.amount for t in last_3_months) / max(months_present, 1)
    else:
        monthly_avg = current_user.monthly_budget * 0.85

    # Build historical monthly totals for LinearRegression
    monthly_totals_map: dict[tuple, float] = {}
    for t in transactions:
        key = (t.date.year, t.date.month)
        monthly_totals_map[key] = monthly_totals_map.get(key, 0) + t.amount
    historical_totals = [monthly_totals_map[k] for k in sorted(monthly_totals_map.keys())]

    results = simulate_future(
        monthly_avg=monthly_avg,
        monthly_budget=current_user.monthly_budget,
        savings_goal=current_user.savings_goal,
        months=req.months,
        reduction_pct=req.reduction_pct,
        extra_expenses=req.extra_expenses,
        extra_income=req.extra_income,
        historical_totals=historical_totals,
    )

    total_savings = results[-1]["cumulative_savings"] if results else 0
    goal_reached_month = next(
        (r["month"] for r in results if r["cumulative_savings"] >= current_user.savings_goal),
        None,
    )

    return {
        "monthly_avg": round(monthly_avg, 2),
        "monthly_budget": current_user.monthly_budget,
        "savings_goal": current_user.savings_goal,
        "projection": results,
        "total_projected_savings": round(total_savings, 2),
        "goal_reached_month": goal_reached_month,
        "summary": (
            f"La ritmul actual, vei economisi {round(total_savings, 0)} RON în {req.months} luni."
            if req.reduction_pct == 0
            else f"Reducând cheltuielile cu {req.reduction_pct}%, vei economisi {round(total_savings, 0)} RON în {req.months} luni."
        ),
    }
