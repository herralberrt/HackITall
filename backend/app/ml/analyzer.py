import pandas as pd
import numpy as np
from sklearn.ensemble import RandomForestClassifier
from sklearn.preprocessing import LabelEncoder
import re

CATEGORY_KEYWORDS = {
    "food": ["restaurant", "food", "pizza", "mcdonalds", "kfc", "uber eats", "glovo",
             "sushi", "burger", "cafenea", "masa", "mancare", "grocery", "supermarket",
             "lidl", "kaufland", "carrefour", "penny", "Metro"],
    "transport": ["uber", "bolt", "taxi", "stb", "metrou", "ratb", "benzina", "petrol",
                  "benzinarie", "rompetrol", "mol", "omv", "transport", "tren", "cfr",
                  "autobuz", "parcare", "parking"],
    "entertainment": ["netflix", "spotify", "steam", "cinema", "cinema city", "hbo",
                      "deezer", "youtube", "games", "joc", "distractie", "bar", "club",
                      "concert", "teatru", "muzeu"],
    "health": ["farmacie", "pharmacy", "doctor", "medic", "spital", "clinica",
               "dentist", "stomatolog", "vitamins", "suplimente", "sport", "sala",
               "fitness", "gym", "world class", "health"],
    "shopping": ["zara", "h&m", "haine", "clothes", "fashion", "emag", "altex",
                 "amazon", "online shop", "ikea", "decathlon", "shoes", "pantofi"],
    "utilities": ["rcs", "digi", "orange", "vodafone", "telekom", "electrica",
                  "gaz", "apa", "utilities", "internet", "telefon", "curent"],
    "rent": ["chirie", "rent", "chirii", "cazare"],
    "savings": ["economii", "savings", "depozit", "investitie"],
}


def categorize_transaction(description: str) -> str:
    desc_lower = description.lower()
    for category, keywords in CATEGORY_KEYWORDS.items():
        for kw in keywords:
            if kw.lower() in desc_lower:
                return category
    return "other"


def compute_wellbeing_score(
    total_spent: float,
    monthly_budget: float,
    savings_goal: float,
    actual_savings: float,
    current_streak: int,
    mood_avg: float,
) -> dict:
    # Budget adherence (0-40 pts)
    if monthly_budget > 0:
        ratio = total_spent / monthly_budget
        if ratio <= 0.7:
            budget_score = 40.0
        elif ratio <= 1.0:
            budget_score = 40.0 * (1 - (ratio - 0.7) / 0.3)
        else:
            budget_score = max(0.0, 40.0 - (ratio - 1.0) * 40)
    else:
        budget_score = 20.0

    # Savings progress (0-20 pts)
    if savings_goal > 0:
        savings_ratio = min(actual_savings / savings_goal, 1.0)
        savings_score = 20.0 * savings_ratio
    else:
        savings_score = 10.0

    # Streak bonus (0-25 pts) — cap at 50 days
    streak_score = min(current_streak * 0.5, 25.0)

    # Mood factor (0-15 pts)  — mood_avg from 1 (terrible) to 5 (great)
    mood_score = (mood_avg - 1) / 4 * 15.0 if mood_avg > 0 else 7.5

    total = budget_score + savings_score + streak_score + mood_score

    return {
        "score": round(total, 1),
        "budget_adherence": round(budget_score, 1),
        "savings_progress": round(savings_score, 1),
        "streak_bonus": round(streak_score, 1),
        "mood_factor": round(mood_score, 1),
    }


def detect_spending_triggers(transactions: list[dict]) -> list[dict]:
    if len(transactions) < 5:
        return []

    df = pd.DataFrame(transactions)
    df["date"] = pd.to_datetime(df["date"])
    df["weekday"] = df["date"].dt.day_name()
    df["hour"] = df["date"].dt.hour

    insights = []

    # Weekday pattern
    weekday_spend = df.groupby("weekday")["amount"].mean().sort_values(ascending=False)
    if len(weekday_spend) >= 2:
        top_day = weekday_spend.index[0]
        top_avg = weekday_spend.iloc[0]
        overall_avg = df["amount"].mean()
        if top_avg > overall_avg * 1.3:
            insights.append({
                "type": "weekday_trigger",
                "message": f"Cheltuiești în medie cu {round((top_avg / overall_avg - 1) * 100)}% mai mult {top_day}.",
                "day": top_day,
            })

    # Unplanned spending pattern
    if "is_planned" in df.columns:
        unplanned = df[df["is_planned"] == False]
        if len(unplanned) > 0:
            unplanned_pct = len(unplanned) / len(df) * 100
            if unplanned_pct > 20:
                insights.append({
                    "type": "unplanned_high",
                    "message": f"{round(unplanned_pct)}% din cheltuieli sunt neplanificate.",
                })

    # Mood correlation
    if "mood" in df.columns and df["mood"].notna().sum() > 3:
        mood_map = {"terrible": 1, "bad": 2, "neutral": 3, "good": 4, "great": 5}
        df["mood_val"] = df["mood"].map(mood_map)
        negative_mood = df[df["mood_val"] <= 2]["amount"].mean()
        positive_mood = df[df["mood_val"] >= 4]["amount"].mean()
        if not np.isnan(negative_mood) and not np.isnan(positive_mood):
            if negative_mood > positive_mood * 1.2:
                insights.append({
                    "type": "mood_spending",
                    "message": f"Cheltuiești cu {round((negative_mood / positive_mood - 1) * 100)}% mai mult când ești stresat/trist.",
                })

    return insights


def simulate_future(
    monthly_avg: float,
    monthly_budget: float,
    savings_goal: float,
    months: int = 6,
    reduction_pct: float = 0.0,
) -> list[dict]:
    results = []
    adjusted_spending = monthly_avg * (1 - reduction_pct / 100)
    running_savings = 0.0

    for i in range(1, months + 1):
        spending = adjusted_spending * (1 + np.random.normal(0, 0.05))
        saved = max(0, monthly_budget - spending)
        running_savings += saved
        results.append({
            "month": i,
            "projected_spending": round(spending, 2),
            "projected_savings": round(saved, 2),
            "cumulative_savings": round(running_savings, 2),
            "on_budget": spending <= monthly_budget,
        })

    return results
