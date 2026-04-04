"""
ML Models:
1. TF-IDF + Naive Bayes  — transaction categorization
2. K-Means               — spending personality profiling
3. IsolationForest       — anomaly detection
4. LinearRegression      — spending forecast
"""

import numpy as np
import pandas as pd
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
from sklearn.cluster import KMeans
from sklearn.ensemble import IsolationForest
from sklearn.linear_model import LinearRegression
from sklearn.preprocessing import StandardScaler

from app.ml.training_data import TRAINING_DATA

# ---------------------------------------------------------------------------
# 1. Transaction Categorizer (TF-IDF + Naive Bayes)
# ---------------------------------------------------------------------------

_descriptions = [d for d, _ in TRAINING_DATA]
_labels = [l for _, l in TRAINING_DATA]

categorizer_pipeline = Pipeline([
    ("tfidf", TfidfVectorizer(
        analyzer="char_wb",
        ngram_range=(2, 4),
        min_df=1,
        sublinear_tf=True,
    )),
    ("clf", MultinomialNB(alpha=0.5)),
])
categorizer_pipeline.fit(_descriptions, _labels)


def categorize_transaction(description: str) -> str:
    """Categorize a transaction description using TF-IDF + Naive Bayes."""
    pred = categorizer_pipeline.predict([description])[0]
    return pred


def categorize_with_confidence(description: str) -> dict:
    """Returns category + confidence score."""
    proba = categorizer_pipeline.predict_proba([description])[0]
    classes = categorizer_pipeline.classes_
    top_idx = np.argmax(proba)
    return {
        "category": classes[top_idx],
        "confidence": round(float(proba[top_idx]), 3),
        "alternatives": [
            {"category": classes[i], "probability": round(float(proba[i]), 3)}
            for i in np.argsort(proba)[-3:][::-1]
            if i != top_idx
        ],
    }


# ---------------------------------------------------------------------------
# 2. Spending Personality Profiler (K-Means, k=5)
# ---------------------------------------------------------------------------

PERSONALITY_PROFILES = {
    0: {
        "name": "Comfort Seeker",
        "emoji": "🍕",
        "color": "#f97316",
        "description": "Cheltuiești mai mult când ești stresat sau obosit. Mâncarea și entertainment-ul sunt principalele categorii.",
        "insight": "Spending-ul tău emoțional e activat de stres. Încearcă să identifici triggerele și să planifici activități gratuite.",
        "tip": "Înainte de o comandă impulsivă, aplică regula celor 10 minute: dacă după 10 min vrei în continuare, abia atunci comandă.",
    },
    1: {
        "name": "Weekend Warrior",
        "emoji": "🎉",
        "color": "#8b5cf6",
        "description": "Cheltuielile tale explodează în weekend. Socializezi mult, ieși des, dar planificarea lipsește.",
        "insight": "Pattern clar: luni-joi ești econom, vineri-duminică bugetul dispare. Setează un buget separat de weekend.",
        "tip": "Stabilește un 'fun budget' de weekend și când se termină, gata. Îți dă libertate și control în același timp.",
    },
    2: {
        "name": "Impulse Buyer",
        "emoji": "🛒",
        "color": "#ef4444",
        "description": "Cumpărăturile neplanificate domină. Online shopping-ul și ofertele sunt principalele tentații.",
        "insight": "Majority of cheltuielilor tale sunt neplanificate. 24h Enforcer-ul e cel mai important tool pentru tine.",
        "tip": "Șterge aplicațiile de shopping de pe telefon și dezactivează notificările de oferte. Reduce friction-ul la zero.",
    },
    3: {
        "name": "Practical Planner",
        "emoji": "📋",
        "color": "#22c55e",
        "description": "Cheltuiești majoritar pe necesități (utilities, food, transport). Ești responsabil financiar.",
        "insight": "Ești pe drumul cel bun! Poți să-ți permiți să aloci mai mult spre obiective de economisire.",
        "tip": "Automatizează un transfer lunar spre economii în prima zi din lună, înainte să cheltui.",
    },
    4: {
        "name": "Tech & Lifestyle",
        "emoji": "💻",
        "color": "#3b82f6",
        "description": "Abonamente, gadgeturi și lifestyle premium. Calitatea contează mai mult decât prețul.",
        "insight": "Ai multe abonamente recurente care se acumulează. Un audit lunar al subscriptions-urilor poate elibera 200-400 RON/lună.",
        "tip": "Listează toate abonamentele active și elimină-le pe cele neutilizate în ultimele 30 de zile.",
    },
}

_kmeans = KMeans(n_clusters=5, random_state=42, n_init=10)
_scaler = StandardScaler()

# Synthetic reference data to initialize K-Means in feature space
_ref_data = np.array([
    # comfort_seeker: high food%, high entertainment%, moderate unplanned
    [0.40, 0.05, 0.25, 0.10, 0.08, 0.07, 0.05, 350, 0.35, 0.8],
    [0.38, 0.04, 0.28, 0.08, 0.07, 0.08, 0.07, 300, 0.30, 0.9],
    # weekend_warrior: high entertainment, high unplanned, high avg_tx
    [0.20, 0.05, 0.35, 0.08, 0.15, 0.10, 0.07, 500, 0.45, 0.6],
    [0.22, 0.04, 0.32, 0.07, 0.18, 0.09, 0.08, 480, 0.50, 0.5],
    # impulse_buyer: high shopping, very high unplanned
    [0.15, 0.05, 0.10, 0.35, 0.10, 0.15, 0.10, 280, 0.70, 0.3],
    [0.18, 0.06, 0.08, 0.38, 0.08, 0.12, 0.10, 250, 0.65, 0.4],
    # practical_planner: high utilities+food, low unplanned
    [0.35, 0.10, 0.08, 0.05, 0.25, 0.12, 0.05, 150, 0.10, 0.2],
    [0.33, 0.12, 0.06, 0.04, 0.28, 0.10, 0.07, 140, 0.08, 0.15],
    # tech_lifestyle: high entertainment+utilities, moderate avg_tx
    [0.15, 0.05, 0.25, 0.15, 0.10, 0.25, 0.05, 400, 0.25, 0.7],
    [0.14, 0.04, 0.22, 0.18, 0.08, 0.28, 0.06, 420, 0.20, 0.75],
])

_scaler.fit(_ref_data)
_kmeans.fit(_scaler.transform(_ref_data))


def _extract_profile_features(transactions: list[dict]) -> np.ndarray:
    """Extract spending profile features from transactions list."""
    if not transactions:
        return np.zeros(10)

    df = pd.DataFrame(transactions)
    total = df["amount"].sum() or 1.0

    def pct(cat):
        return df[df["category"] == cat]["amount"].sum() / total

    food_pct = pct("food")
    transport_pct = pct("transport")
    entertainment_pct = pct("entertainment")
    shopping_pct = pct("shopping")
    utilities_pct = pct("utilities")
    other_pct = 1 - food_pct - transport_pct - entertainment_pct - shopping_pct - utilities_pct

    avg_tx = df["amount"].mean()
    unplanned_pct = df[df.get("is_planned", pd.Series([True]*len(df))) == False].shape[0] / len(df) if "is_planned" in df.columns else 0.2

    # Spending volatility (coefficient of variation)
    volatility = df["amount"].std() / avg_tx if avg_tx > 0 else 0.5

    # Mood-weighted spending (higher = spends more when bad mood)
    mood_map = {"terrible": 1, "bad": 2, "neutral": 3, "good": 4, "great": 5}
    if "mood" in df.columns and df["mood"].notna().sum() > 2:
        df["mood_val"] = df["mood"].map(mood_map).fillna(3)
        bad_mood_spend = df[df["mood_val"] <= 2]["amount"].mean() if len(df[df["mood_val"] <= 2]) > 0 else avg_tx
        mood_stress_factor = bad_mood_spend / avg_tx if avg_tx > 0 else 1.0
    else:
        mood_stress_factor = 0.5

    return np.array([
        food_pct, transport_pct, entertainment_pct, shopping_pct,
        utilities_pct, max(0, min(1, other_pct)),
        0.0,  # reserved
        avg_tx, unplanned_pct, min(mood_stress_factor, 2.0)
    ])


def get_spending_personality(transactions: list[dict]) -> dict:
    """Returns the spending personality profile using rule-based weighted scoring."""
    if len(transactions) < 5:
        return {**PERSONALITY_PROFILES[3], "cluster": 3, "confidence": "low"}

    df = pd.DataFrame(transactions)
    total = df["amount"].sum() or 1.0

    def pct(cat: str) -> float:
        return df[df["category"] == cat]["amount"].sum() / total

    food_pct = pct("food")
    entertainment_pct = pct("entertainment")
    shopping_pct = pct("shopping")
    utilities_pct = pct("utilities")
    savings_pct = pct("savings")

    avg_tx = df["amount"].mean()
    avg_norm = min(avg_tx / 2000.0, 1.0)

    if "is_planned" in df.columns:
        mask_unplanned = df["is_planned"] == False
        unplanned_count_pct = mask_unplanned.sum() / len(df)
        unplanned_amount_pct = df.loc[mask_unplanned, "amount"].sum() / total
    else:
        unplanned_count_pct = 0.3
        unplanned_amount_pct = 0.3

    mood_map = {"terrible": 1, "bad": 2, "neutral": 3, "good": 4, "great": 5}
    if "mood" in df.columns and df["mood"].notna().sum() > 2:
        df["mood_val"] = df["mood"].map(mood_map).fillna(3)
        bad_df = df[df["mood_val"] <= 2]
        bad_mood_spend = bad_df["amount"].mean() if len(bad_df) > 0 else avg_tx
        mood_stress = min(bad_mood_spend / avg_tx, 2.0) if avg_tx > 0 else 1.0
    else:
        mood_stress = 0.5

    scores = [0.0] * 5

    # 0: Comfort Seeker — food + entertainment driven, mood-triggered spending
    scores[0] = food_pct * 3.0 + entertainment_pct * 2.5 + max(0.0, mood_stress - 0.5) * 1.5

    # 1: Weekend Warrior — entertainment heavy, high unplanned count, higher avg tx
    scores[1] = entertainment_pct * 3.5 + unplanned_count_pct * 1.5 + avg_norm * 0.8

    # 2: Impulse Buyer — shopping dominant + high unplanned spend fraction
    scores[2] = shopping_pct * 4.5 + unplanned_amount_pct * 3.5

    # 3: Practical Planner — savings present + very planned spending
    scores[3] = savings_pct * 5.0 + max(0.0, 0.3 - unplanned_count_pct) * 6.0 + (utilities_pct + food_pct) * 1.0

    # 4: Tech & Lifestyle — utilities subscriptions, moderate-high avg tx
    scores[4] = utilities_pct * 3.5 + entertainment_pct * 2.0 + avg_norm * 2.0

    cluster = int(np.argmax(scores))
    sorted_scores = sorted(scores, reverse=True)
    gap = sorted_scores[0] - sorted_scores[1]
    confidence = "high" if gap > 0.8 else "medium" if gap > 0.3 else "low"

    return {**PERSONALITY_PROFILES[cluster], "cluster": cluster, "confidence": confidence}


# ---------------------------------------------------------------------------
# 3. Anomaly Detection (IsolationForest)
# ---------------------------------------------------------------------------

_anomaly_detector = IsolationForest(contamination=0.1, random_state=42)
_anomaly_fitted = False


def detect_anomalies(transactions: list[dict]) -> list[dict]:
    """Detect anomalous transactions using IsolationForest."""
    global _anomaly_fitted

    if len(transactions) < 10:
        return []

    df = pd.DataFrame(transactions)
    df["date"] = pd.to_datetime(df["date"])
    df["hour"] = df["date"].dt.hour
    df["weekday"] = df["date"].dt.dayofweek

    features = df[["amount", "hour", "weekday"]].fillna(0).values

    _anomaly_detector.fit(features)
    scores = _anomaly_detector.decision_function(features)
    predictions = _anomaly_detector.predict(features)

    anomalies = []
    for i, (pred, score) in enumerate(zip(predictions, scores)):
        if pred == -1:
            row = transactions[i]
            anomalies.append({
                "transaction_id": row.get("id"),
                "amount": row.get("amount"),
                "description": row.get("description", ""),
                "date": str(row.get("date", "")),
                "anomaly_score": round(float(score), 4),
                "reason": _explain_anomaly(row, df, i),
            })

    return anomalies


def _explain_anomaly(tx: dict, df: pd.DataFrame, idx: int) -> str:
    avg = df["amount"].mean()
    amount = tx.get("amount", 0)
    if amount > avg * 3:
        return f"Sumă neobișnuit de mare ({amount:.0f} RON vs. medie {avg:.0f} RON)"
    hour = pd.to_datetime(tx.get("date", "")).hour if tx.get("date") else 12
    if hour >= 22 or hour <= 5:
        return f"Tranzacție la oră neobișnuită ({hour}:00)"
    return "Pattern neobișnuit față de istoricul tău"


# ---------------------------------------------------------------------------
# 4. Spending Forecast (LinearRegression on monthly totals)
# ---------------------------------------------------------------------------

def forecast_spending(monthly_totals: list[float], months_ahead: int = 6) -> list[dict]:
    """
    Fits a LinearRegression on historical monthly totals and forecasts future months.
    Falls back to moving average if insufficient data.
    """
    if len(monthly_totals) < 3:
        avg = np.mean(monthly_totals) if monthly_totals else 2000.0
        return [
            {"month": i + 1, "projected_spending": round(avg, 2)}
            for i in range(months_ahead)
        ]

    X = np.arange(len(monthly_totals)).reshape(-1, 1)
    y = np.array(monthly_totals)

    model = LinearRegression()
    model.fit(X, y)

    results = []
    for i in range(months_ahead):
        x_pred = np.array([[len(monthly_totals) + i]])
        pred = float(model.predict(x_pred)[0])
        pred = max(0, pred)
        results.append({"month": i + 1, "projected_spending": round(pred, 2)})

    return results


# ---------------------------------------------------------------------------
# 5. Wellbeing Score (unchanged, rule-based is correct here)
# ---------------------------------------------------------------------------

def compute_wellbeing_score(
    total_spent: float,
    monthly_budget: float,
    savings_goal: float,
    actual_savings: float,
    current_streak: int,
    mood_avg: float,
) -> dict:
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

    if savings_goal > 0:
        savings_ratio = min(actual_savings / savings_goal, 1.0)
        savings_score = 30.0 * savings_ratio
    else:
        savings_score = 15.0

    streak_score = min(current_streak * 1.5, 15.0)
    mood_score = (mood_avg - 1) / 4 * 15.0 if mood_avg > 0 else 7.5
    total = budget_score + savings_score + streak_score + mood_score

    return {
        "score": round(total, 1),
        "budget_adherence": round(budget_score, 1),
        "savings_progress": round(savings_score, 1),
        "streak_bonus": round(streak_score, 1),
        "mood_factor": round(mood_score, 1),
    }


# ---------------------------------------------------------------------------
# 6. Spending Triggers Detection
# ---------------------------------------------------------------------------

def detect_spending_triggers(transactions: list[dict]) -> list[dict]:
    if len(transactions) < 5:
        return []

    df = pd.DataFrame(transactions)
    df["date"] = pd.to_datetime(df["date"])
    df["weekday"] = df["date"].dt.day_name()
    df["hour"] = df["date"].dt.hour

    insights = []

    weekday_spend = df.groupby("weekday")["amount"].mean().sort_values(ascending=False)
    if len(weekday_spend) >= 2:
        top_day = weekday_spend.index[0]
        top_avg = weekday_spend.iloc[0]
        overall_avg = df["amount"].mean()
        if top_avg > overall_avg * 1.3:
            insights.append({
                "type": "weekday_trigger",
                "icon": "📅",
                "message": f"Cheltuiești în medie cu {round((top_avg / overall_avg - 1) * 100)}% mai mult {top_day}.",
                "day": top_day,
            })

    if "is_planned" in df.columns:
        unplanned = df[df["is_planned"] == False]
        if len(unplanned) > 0:
            unplanned_pct = len(unplanned) / len(df) * 100
            if unplanned_pct > 20:
                insights.append({
                    "type": "unplanned_high",
                    "icon": "⚡",
                    "message": f"{round(unplanned_pct)}% din cheltuieli sunt neplanificate.",
                })

    if "mood" in df.columns and df["mood"].notna().sum() > 3:
        mood_map = {"terrible": 1, "bad": 2, "neutral": 3, "good": 4, "great": 5}
        df["mood_val"] = df["mood"].map(mood_map)
        negative_spend = df[df["mood_val"] <= 2]["amount"].mean()
        positive_spend = df[df["mood_val"] >= 4]["amount"].mean()
        if not np.isnan(negative_spend) and not np.isnan(positive_spend) and positive_spend > 0:
            if negative_spend > positive_spend * 1.2:
                insights.append({
                    "type": "mood_spending",
                    "icon": "😟",
                    "message": f"Cheltuiești cu {round((negative_spend / positive_spend - 1) * 100)}% mai mult când ești stresat/trist.",
                })

    return insights


# ---------------------------------------------------------------------------
# 7. Future Simulation (enhanced with LinearRegression)
# ---------------------------------------------------------------------------

def simulate_future(
    monthly_avg: float,
    monthly_budget: float,
    savings_goal: float,
    months: int = 6,
    reduction_pct: float = 0.0,
    extra_expenses: float = 0.0,
    extra_income: float = 0.0,
    historical_totals: list[float] = None,
) -> list[dict]:
    adjusted = monthly_avg * (1 - reduction_pct / 100)

    if historical_totals and len(historical_totals) >= 3:
        ml_forecast = forecast_spending(
            [t * (1 - reduction_pct / 100) for t in historical_totals],
            months_ahead=months,
        )
        base_values = [r["projected_spending"] for r in ml_forecast]
    else:
        base_values = [adjusted] * months

    # Apply extra expenses and extra income on top of forecast
    effective_budget = monthly_budget + extra_income
    base_values = [v + extra_expenses for v in base_values]

    results = []
    running_savings = 0.0

    for i, base in enumerate(base_values):
        spending = max(0, base)
        saved = max(0, effective_budget - spending)
        running_savings += saved
        results.append({
            "month": i + 1,
            "projected_spending": round(spending, 2),
            "projected_savings": round(saved, 2),
            "cumulative_savings": round(running_savings, 2),
            "on_budget": spending <= effective_budget,
        })

    return results
