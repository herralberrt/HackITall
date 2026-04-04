#!/usr/bin/env python3
"""Seed script for Paylo demo data — 6 months of realistic Romanian spending."""

import random
from datetime import datetime, timedelta, timezone

from app.database import engine, Base, SessionLocal
from app.models.models import (
    User, Transaction, BudgetCategory, HabitStreak,
    MoodLog, WellbeingScore, CategoryType, MoodType,
    PurchaseMood, PurchaseMoodType,
)
from app.services.auth_service import get_password_hash
from app.ml.analyzer import compute_wellbeing_score


def rand_date(year, month, day_min=1, day_max=28):
    d_min = max(1, min(day_min, 28))
    d_max = max(d_min, min(day_max, 28))
    day = random.randint(d_min, d_max)
    hour = random.randint(8, 22)
    minute = random.randint(0, 59)
    return datetime(year, month, day, hour, minute, tzinfo=timezone.utc)


# ── Transaction templates per month ──────────────────────────────────────
# (description, category, amount, is_planned, mood | None)

FIXED_MONTHLY = [
    ("Chirie apartament Titan", "rent", 1800, True, None),
    ("Digi Internet + TV", "utilities", 55, True, None),
    ("Orange Abonament", "utilities", 35, True, None),
    ("Netflix Premium", "entertainment", 45, True, None),
    ("Spotify Premium", "entertainment", 25, True, None),
    ("World Class Sala", "health", 149, True, None),
]

GROCERY_STORES = ["Kaufland", "Lidl", "Carrefour", "Mega Image"]
FOOD_DELIVERY = [
    ("Glovo - Shaorma", 38, 55),
    ("Glovo - McDonald's", 35, 50),
    ("Tazz - Pizza Hut", 40, 65),
    ("Glovo - KFC", 30, 48),
    ("Bolt Food - Sushi", 55, 85),
]
BOLT_RIDES = [("Bolt Ride", 15, 45)]
UNPLANNED_EXTRAS = {
    "november": [
        ("Zara România", "shopping", 340, "good"),
        ("Ieșire bar Centrul Vechi", "entertainment", 125, "great"),
        ("Steam - Joc nou", "entertainment", 119, "neutral"),
    ],
    "december": [
        ("Cadou mama - Crăciun", "shopping", 280, "good"),
        ("Cadou tata - Crăciun", "shopping", 350, "good"),
        ("Cadou prietenă - Crăciun", "shopping", 420, "neutral"),
        ("H&M - Haine iarnă", "shopping", 380, "neutral"),
        ("Revelion outfit", "shopping", 290, "good"),
        ("Ieșire Centrul Vechi", "entertainment", 220, "great"),
    ],
    "january": [
        ("Farmacie - Vitamine", "health", 85, "neutral"),
        ("eMAG - Căști bluetooth", "shopping", 180, "good"),
    ],
    "february": [
        ("Cadou Valentine's Day", "shopping", 200, "good"),
        ("Restaurant romantic", "food", 180, "great"),
        ("Decathlon - echipament sport", "shopping", 250, "good"),
    ],
    "march": [
        ("Dr. Max Farmacie", "health", 65, "neutral"),
        ("Altex - Mouse nou", "shopping", 120, "neutral"),
    ],
    "april": [
        ("Emag - Cărți", "shopping", 85, "good"),
    ],
}


# chaos_level controls how many unplanned expenses per month (0.0 - 1.0)
MONTHS = [
    # (year, month, name, grocery_trips, n_deliveries, n_rides, chaos_key)
    (2025, 11, "november", 4, 3, 3, 0.5),
    (2025, 12, "december", 5, 4, 4, 0.9),
    (2026, 1, "january", 4, 2, 2, 0.3),
    (2026, 2, "february", 4, 2, 2, 0.4),
    (2026, 3, "march", 4, 1, 2, 0.2),
    (2026, 4, "april", 2, 1, 1, 0.15),
]

MOOD_PROFILES = {
    "november": ["neutral", "good", "neutral", "neutral", "good", "bad", "good"],
    "december": ["good", "neutral", "bad", "bad", "great", "neutral", "bad", "neutral"],
    "january": ["bad", "neutral", "neutral", "good", "neutral", "good"],
    "february": ["good", "good", "neutral", "great", "good", "good"],
    "march": ["good", "great", "good", "good", "great", "good"],
    "april": ["great", "good", "great", "good"],
}


def create_transactions(db, user_id):
    """Generate 6 months of realistic transactions."""
    all_txs = []

    for year, month, name, n_grocery, n_delivery, n_rides, chaos in MONTHS:
        # Fixed monthly expenses (day 1-5)
        for desc, cat, amount, planned, mood in FIXED_MONTHLY:
            tx = Transaction(
                user_id=user_id,
                amount=amount,
                description=desc,
                category=CategoryType(cat),
                date=rand_date(year, month, 1, 5),
                mood=MoodType(mood) if mood else None,
                is_planned=planned,
                is_pending=False,
                bundled_savings=0.0,
            )
            all_txs.append(tx)

        # Grocery trips (spread across month)
        for i in range(n_grocery):
            store = random.choice(GROCERY_STORES)
            amount = round(random.uniform(140, 320), 2)
            day_start = 2 + i * 7
            tx = Transaction(
                user_id=user_id,
                amount=amount,
                description=f"{store} - cumpărături săptămânale",
                category=CategoryType.food,
                date=rand_date(year, month, day_start, min(day_start + 5, 28)),
                is_planned=True,
                is_pending=False,
                bundled_savings=0.0,
            )
            all_txs.append(tx)

        # Food deliveries (unplanned)
        for i in range(n_delivery):
            tmpl = random.choice(FOOD_DELIVERY)
            amount = round(random.uniform(tmpl[1], tmpl[2]), 2)
            mood = random.choice(["neutral", "bad", "neutral"])
            tx = Transaction(
                user_id=user_id,
                amount=amount,
                description=tmpl[0],
                category=CategoryType.food,
                date=rand_date(year, month, 5, 27),
                mood=MoodType(mood),
                is_planned=False,
                is_pending=False,
                bundled_savings=round(amount * 0.15, 2),
            )
            all_txs.append(tx)

        # Bolt rides (unplanned)
        for i in range(n_rides):
            amount = round(random.uniform(15, 42), 2)
            tx = Transaction(
                user_id=user_id,
                amount=amount,
                description="Bolt Ride",
                category=CategoryType.transport,
                date=rand_date(year, month, 3, 27),
                mood=MoodType("neutral"),
                is_planned=False,
                is_pending=False,
                bundled_savings=round(amount * 0.15, 2),
            )
            all_txs.append(tx)

        # Month-specific unplanned extras
        extras = UNPLANNED_EXTRAS.get(name, [])
        for desc, cat, amount, mood in extras:
            variation = round(amount * random.uniform(0.9, 1.1), 2)
            tx = Transaction(
                user_id=user_id,
                amount=variation,
                description=desc,
                category=CategoryType(cat),
                date=rand_date(year, month, 8, 26),
                mood=MoodType(mood),
                is_planned=False,
                is_pending=False,
                bundled_savings=round(variation * 0.15, 2) if variation > 50 else 0,
            )
            all_txs.append(tx)

    db.add_all(all_txs)
    db.commit()
    return all_txs


def create_pending_transactions(db, user_id):
    """Create 2 pending transactions for 24h enforcer demo."""
    now = datetime.now(timezone.utc)
    pending = [
        Transaction(
            user_id=user_id,
            amount=189.99,
            description="eMAG - Căști wireless Sony",
            category=CategoryType.shopping,
            date=now - timedelta(hours=20),
            mood=MoodType.neutral,
            is_planned=False,
            is_pending=True,
            pending_until=now + timedelta(hours=4),
            bundled_savings=0.0,
        ),
        Transaction(
            user_id=user_id,
            amount=75.0,
            description="Nike - Tricou running",
            category=CategoryType.shopping,
            date=now - timedelta(hours=10),
            mood=MoodType.good,
            is_planned=False,
            is_pending=True,
            pending_until=now + timedelta(hours=14),
            bundled_savings=0.0,
        ),
    ]
    db.add_all(pending)
    db.commit()


def create_mood_logs(db, user_id):
    """Generate mood logs over 6 months."""
    for year, month, name, *_ in MONTHS:
        moods = MOOD_PROFILES.get(name, ["neutral"])
        for i, mood_val in enumerate(moods):
            day = min(2 + i * 4, 28)
            log = MoodLog(
                user_id=user_id,
                mood=MoodType(mood_val),
                note=None,
                date=rand_date(year, month, day, day),
            )
            db.add(log)
    db.commit()


def create_wellbeing_scores(db, user_id, transactions):
    """Compute and store weekly wellbeing scores."""
    mood_map = {"terrible": 1, "bad": 2, "neutral": 3, "good": 4, "great": 5}

    for year, month, name, *_ in MONTHS:
        monthly_txs = [
            t for t in transactions
            if t.date.month == month and t.date.year == year and not t.is_pending
        ]
        total_spent = sum(t.amount for t in monthly_txs)
        total_bundled = sum(t.bundled_savings for t in monthly_txs)

        moods = MOOD_PROFILES.get(name, ["neutral"])
        mood_avg = sum(mood_map.get(m, 3) for m in moods) / len(moods)

        # Streak increases over time (story: user improves)
        month_index = MONTHS.index((year, month, name, *_[0:]))
        streak = max(0, (month_index - 1) * 5 + random.randint(0, 4))

        result = compute_wellbeing_score(
            total_spent=total_spent,
            monthly_budget=4500.0,
            savings_goal=800.0,
            actual_savings=total_bundled,
            current_streak=streak,
            mood_avg=mood_avg,
        )

        # Store 4 weekly snapshots per month
        for week in range(4):
            score_entry = WellbeingScore(
                user_id=user_id,
                score=round(result["score"] + random.uniform(-3, 3), 1),
                budget_adherence=result["budget_adherence"],
                savings_progress=result["savings_progress"],
                streak_bonus=result["streak_bonus"],
                mood_factor=result["mood_factor"],
                date=rand_date(year, month, 1 + week * 7, min(7 + week * 7, 28)),
            )
            db.add(score_entry)
    db.commit()


def create_budget_categories(db, user_id):
    """Set budget limits for current month."""
    now = datetime.now()
    limits = [
        (CategoryType.rent, 1800),
        (CategoryType.food, 800),
        (CategoryType.transport, 200),
        (CategoryType.entertainment, 300),
        (CategoryType.health, 200),
        (CategoryType.shopping, 400),
        (CategoryType.utilities, 150),
        (CategoryType.savings, 800),
    ]
    for cat, limit in limits:
        for m_offset in range(6):
            month = ((now.month - 1 - m_offset) % 12) + 1
            year = now.year if (now.month - m_offset) > 0 else now.year - 1
            bc = BudgetCategory(
                user_id=user_id,
                category=cat,
                limit=limit,
                month=month,
                year=year,
            )
            db.add(bc)
    db.commit()


def create_habit_streak(db, user_id):
    """Create current habit streak data."""
    streak = HabitStreak(
        user_id=user_id,
        current_streak=14,
        longest_streak=21,
        last_check_date=datetime.now(timezone.utc) - timedelta(hours=8),
        total_days_on_budget=89,
    )
    db.add(streak)
    db.commit()


def create_purchase_moods(db, user_id, transactions):
    """Seed purchase mood logs — imediat după cumpărare + follow-up la 2 luni (demo)."""
    # Alege tranzacții > 100 RON neplanificate pentru demo
    big_unplanned = [
        t for t in transactions
        if t.amount > 100 and not t.is_planned and not t.is_pending
    ][:8]  # max 8 pentru demo

    PURCHASE_MOOD_DEMO = [
        # (mood_at_purchase, mood_at_followup | None)
        (PurchaseMoodType.happy, PurchaseMoodType.very_disappointed),      # regret clasic
        (PurchaseMoodType.very_happy, PurchaseMoodType.disappointed),       # regret
        (PurchaseMoodType.satisfied, PurchaseMoodType.satisfied),           # ok
        (PurchaseMoodType.happy, PurchaseMoodType.happy),                   # bun
        (PurchaseMoodType.satisfied, None),                                 # fără follow-up încă
        (PurchaseMoodType.happy, None),                                     # pending follow-up
        (PurchaseMoodType.very_happy, PurchaseMoodType.very_happy),        # excelent
        (PurchaseMoodType.disappointed, PurchaseMoodType.very_disappointed), # rău de la început
    ]

    now = datetime.now(timezone.utc)
    for i, tx in enumerate(big_unplanned):
        mood_purchase, mood_followup = PURCHASE_MOOD_DEMO[i % len(PURCHASE_MOOD_DEMO)]
        purchased_at = tx.date if tx.date.tzinfo else tx.date.replace(tzinfo=timezone.utc)
        followup_due = purchased_at + timedelta(days=60)

        # Dacă follow-up-ul e în trecut și avem valoare demo → marchează ca completat
        followup_completed_at = None
        if mood_followup and followup_due <= now:
            followup_completed_at = followup_due + timedelta(days=random.randint(0, 5))

        pm = PurchaseMood(
            user_id=user_id,
            transaction_id=tx.id,
            transaction_description=tx.description,
            transaction_amount=tx.amount,
            mood_at_purchase=mood_purchase,
            purchased_at=purchased_at,
            followup_due_at=followup_due,
            mood_at_followup=mood_followup if followup_completed_at else None,
            followup_completed_at=followup_completed_at,
        )
        db.add(pm)
    db.commit()


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # Check if demo user already exists
    existing = db.query(User).filter(User.email == "demo@paylo.ro").first()
    if existing:
        print("⚠️  Demo user already exists. Skipping seed.")
        db.close()
        return

    print("🌱 Seeding Paylo demo data...")

    # Create demo user
    user = User(
        email="demo@paylo.ro",
        hashed_password=get_password_hash("demo123"),
        full_name="Alex Popescu",
        monthly_budget=4500.0,
        savings_goal=800.0,
        financial_values="familie, calatorii, siguranta financiara",
        stress_triggers="oboseala, deadline-uri la munca, certuri",
        main_goal="fond urgenta",
        strict_level=3,
    )
    db.add(user)
    db.commit()
    db.refresh(user)
    print(f"   ✅ User: {user.email}")

    # Generate data
    txs = create_transactions(db, user.id)
    print(f"   ✅ Transactions: {len(txs)}")

    create_pending_transactions(db, user.id)
    print("   ✅ Pending transactions (24h Enforcer demo)")

    create_mood_logs(db, user.id)
    print("   ✅ Mood logs")

    create_wellbeing_scores(db, user.id, txs)
    print("   ✅ Wellbeing scores")

    create_budget_categories(db, user.id)
    print("   ✅ Budget categories")

    create_habit_streak(db, user.id)
    print("   ✅ Habit streaks")

    create_purchase_moods(db, user.id, txs)
    print("   ✅ Purchase mood logs (cu follow-up-uri demo)")

    db.close()
    print("\n🎉 Seed complete! Login: demo@paylo.ro / demo123")


if __name__ == "__main__":
    seed()
