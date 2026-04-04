<<<<<<< HEAD
"""
Script de seed pentru date demo.
Creează un user demo cu 6 luni de tranzacții realiste.
Run: python seed.py
"""
import sys
import os
sys.path.insert(0, os.path.dirname(__file__))

from datetime import datetime, timedelta
import random
from app.database import SessionLocal, engine
from app.models.models import Base, User, Transaction, BudgetCategory, HabitStreak, MoodLog, CategoryType, MoodType
from app.services.auth_service import get_password_hash

Base.metadata.create_all(bind=engine)

DEMO_EMAIL = "demo@finwell.ro"
DEMO_PASSWORD = "demo1234"
DEMO_NAME = "Alexandru Demo"
MONTHLY_BUDGET = 4500.0
SAVINGS_GOAL = 600.0

TRANSACTION_TEMPLATES = [
    # food (frequent, variable)
    ("Kaufland cumparaturi saptamanale", "food", 180, 320, True),
    ("Lidl supermarket", "food", 60, 150, True),
    ("Glovo pizza delivery", "food", 45, 90, False),
    ("Uber Eats burger", "food", 50, 85, False),
    ("Restaurant Vivo pranz", "food", 60, 120, True),
    ("Cafenea Bob cafea", "food", 20, 45, True),
    ("McDonald's", "food", 30, 55, False),
    ("Mega Image seara", "food", 25, 70, True),
    # transport
    ("Bolt taxi", "transport", 15, 40, False),
    ("Benzina Rompetrol", "transport", 200, 350, True),
    ("Parcare mall", "transport", 10, 20, True),
    ("Uber ride", "transport", 12, 35, False),
    ("CFR tren Bucuresti", "transport", 50, 120, True),
    # entertainment
    ("Netflix abonament luna", "entertainment", 42, 42, True),
    ("Spotify Premium", "entertainment", 25, 25, True),
    ("Cinema City bilet", "entertainment", 30, 60, False),
    ("Steam joc", "entertainment", 60, 200, False),
    ("Bar weekend", "entertainment", 80, 180, False),
    ("Concert bilet", "entertainment", 100, 250, False),
    # health
    ("World Class abonament", "health", 200, 200, True),
    ("Farmacie Catena", "health", 30, 80, True),
    ("Consultatii Regina Maria", "health", 150, 300, True),
    ("Suplimente vitamine", "health", 50, 100, True),
    # shopping
    ("eMAG comanda online", "shopping", 100, 500, False),
    ("Zara haine", "shopping", 150, 400, False),
    ("Decathlon sport", "shopping", 80, 250, False),
    ("IKEA mobila", "shopping", 200, 600, False),
    ("Amazon Romania", "shopping", 50, 200, False),
    # utilities
    ("Digi Romania internet", "utilities", 50, 50, True),
    ("Orange telefon abonament", "utilities", 90, 90, True),
    ("Electrica curent", "utilities", 150, 280, True),
    ("Engie gaz factura", "utilities", 100, 220, True),
    # rent
    ("Chirie apartament luna", "rent", 1500, 1500, True),
]

MOODS = list(MoodType)
MOOD_WEIGHTS = [0.05, 0.15, 0.35, 0.30, 0.15]  # terrible, bad, neutral, good, great


def random_date_in_month(year: int, month: int) -> datetime:
    import calendar
    max_day = calendar.monthrange(year, month)[1]
    day = random.randint(1, max_day)
    hour = random.randint(8, 22)
    minute = random.randint(0, 59)
    return datetime(year, month, day, hour, minute)


def seed():
    db = SessionLocal()

    # Clean up existing demo user
    existing = db.query(User).filter(User.email == DEMO_EMAIL).first()
    if existing:
        print(f"User demo exista deja (id={existing.id}). Sterge si recreeaza? (y/n): ", end="")
        if input().strip().lower() != "y":
            db.close()
            return
        db.query(Transaction).filter(Transaction.user_id == existing.id).delete()
        db.query(BudgetCategory).filter(BudgetCategory.user_id == existing.id).delete()
        db.query(HabitStreak).filter(HabitStreak.user_id == existing.id).delete()
        db.query(MoodLog).filter(MoodLog.user_id == existing.id).delete()
        db.delete(existing)
        db.commit()

    # Create user
    user = User(
        email=DEMO_EMAIL,
        hashed_password=get_password_hash(DEMO_PASSWORD),
        full_name=DEMO_NAME,
        monthly_budget=MONTHLY_BUDGET,
        savings_goal=SAVINGS_GOAL,
=======
#!/usr/bin/env python3
"""Seed script for FinWell demo data — 6 months of realistic Romanian spending."""

import random
from datetime import datetime, timedelta, timezone

from app.database import engine, Base, SessionLocal
from app.models.models import (
    User, Transaction, BudgetCategory, HabitStreak,
    MoodLog, WellbeingScore, CategoryType, MoodType,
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


def seed():
    Base.metadata.create_all(bind=engine)
    db = SessionLocal()

    # Check if demo user already exists
    existing = db.query(User).filter(User.email == "demo@finwell.ro").first()
    if existing:
        print("⚠️  Demo user already exists. Skipping seed.")
        db.close()
        return

    print("🌱 Seeding FinWell demo data...")

    # Create demo user
    user = User(
        email="demo@finwell.ro",
        hashed_password=get_password_hash("demo123"),
        full_name="Alex Popescu",
        monthly_budget=4500.0,
        savings_goal=800.0,
>>>>>>> nick
    )
    db.add(user)
    db.commit()
    db.refresh(user)
<<<<<<< HEAD
    print(f"User creat: {user.email} (id={user.id})")

    # Seed HabitStreak
    streak = HabitStreak(user_id=user.id, current_streak=12, longest_streak=21, total_days_on_budget=67)
    db.add(streak)

    # Seed 6 months of transactions
    now = datetime.now()
    total_tx = 0

    for months_back in range(5, -1, -1):
        target_month = now.month - months_back
        target_year = now.year
        while target_month <= 0:
            target_month += 12
            target_year -= 1

        # Pick 25-40 transactions per month
        num_tx = random.randint(25, 40)
        templates = random.choices(TRANSACTION_TEMPLATES, k=num_tx)

        for desc_template, cat, min_amt, max_amt, is_planned in templates:
            amount = round(random.uniform(min_amt, max_amt), 2)
            date = random_date_in_month(target_year, target_month)
            mood = random.choices(MOODS, weights=MOOD_WEIGHTS)[0] if random.random() > 0.4 else None

            # Simulate: more impulsive spending when bad mood
            if mood in [MoodType.bad, MoodType.terrible] and not is_planned:
                amount = round(amount * random.uniform(1.1, 1.4), 2)

            tx = Transaction(
                user_id=user.id,
                amount=amount,
                description=desc_template,
                category=CategoryType(cat),
                date=date,
                mood=mood,
                is_planned=is_planned,
                is_pending=False,
                bundled_savings=round(amount * 0.15, 2) if not is_planned else 0.0,
            )
            db.add(tx)
            total_tx += 1

        # Budget categories for each month
        budget_limits = {
            "food": 800, "transport": 400, "entertainment": 300,
            "health": 250, "shopping": 500, "utilities": 400,
        }
        for cat_name, limit in budget_limits.items():
            bc = BudgetCategory(
                user_id=user.id,
                category=CategoryType(cat_name),
                limit=float(limit),
                month=target_month,
                year=target_year,
            )
            db.add(bc)

    # Mood logs (independent, daily)
    for days_back in range(60, 0, -1):
        log_date = now - timedelta(days=days_back)
        mood = random.choices(MOODS, weights=MOOD_WEIGHTS)[0]
        ml = MoodLog(user_id=user.id, mood=mood, date=log_date)
        db.add(ml)

    db.commit()
    db.close()

    print(f"Seed complet: {total_tx} tranzactii create pe 6 luni.")
    print(f"\nCredentiale demo:\n  Email: {DEMO_EMAIL}\n  Password: {DEMO_PASSWORD}")
=======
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

    db.close()
    print("\n🎉 Seed complete! Login: demo@finwell.ro / demo123")
>>>>>>> nick


if __name__ == "__main__":
    seed()
