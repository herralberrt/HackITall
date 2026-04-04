"""
ML Insights router — expune spending personality, anomaly detection,
categorization confidence și forecast ML.
"""
from datetime import datetime
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Transaction, User
from app.services.auth_service import get_current_user
from app.ml.models import (
    get_spending_personality,
    detect_anomalies,
    categorize_with_confidence,
    forecast_spending,
)

router = APIRouter()


def _get_tx_list(user: User, db: Session, limit: int = 90) -> list[dict]:
    txs = (
        db.query(Transaction)
        .filter(
            Transaction.user_id == user.id,
            Transaction.is_pending == False,
            Transaction.date <= datetime.now(),
        )
        .order_by(Transaction.date.desc())
        .limit(limit)
        .all()
    )
    return [
        {
            "id": t.id,
            "amount": t.amount,
            "description": t.description,
            "category": t.category.value if t.category else "other",
            "date": t.date,
            "mood": t.mood.value if t.mood else None,
            "is_planned": t.is_planned,
        }
        for t in txs
    ]


@router.get("/personality")
def get_personality(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    K-Means spending personality profiling.
    Returns personality type, description, insight and actionable tip.
    """
    txs = _get_tx_list(current_user, db, limit=90)
    return get_spending_personality(txs)


@router.get("/anomalies")
def get_anomalies(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    IsolationForest anomaly detection on recent transactions.
    """
    txs = _get_tx_list(current_user, db, limit=60)
    anomalies = detect_anomalies(txs)
    return {"count": len(anomalies), "anomalies": anomalies}


@router.get("/categorize")
def categorize_description(
    description: str,
    current_user: User = Depends(get_current_user),
):
    """
    TF-IDF + Naive Bayes categorization with confidence scores.
    Useful for frontend live-preview when user types a transaction description.
    """
    return categorize_with_confidence(description)


@router.get("/forecast")
def get_forecast(
    months_ahead: int = 6,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    LinearRegression forecast on monthly spending totals.
    """
    from datetime import datetime
    txs = (
        db.query(Transaction)
        .filter(Transaction.user_id == current_user.id, Transaction.is_pending == False)
        .all()
    )

    # Group by month
    monthly: dict[tuple, float] = {}
    for t in txs:
        key = (t.date.year, t.date.month)
        monthly[key] = monthly.get(key, 0) + t.amount

    sorted_months = sorted(monthly.keys())
    totals = [monthly[k] for k in sorted_months]
    labels = [f"{k[1]:02d}/{k[0]}" for k in sorted_months]

    forecast = forecast_spending(totals, months_ahead=months_ahead)

    return {
        "historical": [
            {"label": labels[i], "amount": round(totals[i], 2)}
            for i in range(len(totals))
        ],
        "forecast": forecast,
        "model": "LinearRegression",
    }
