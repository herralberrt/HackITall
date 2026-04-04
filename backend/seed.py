#!/usr/bin/env python3
"""Seed script for Paylo demo data — 6 months of realistic Romanian spending."""

import random
from datetime import datetime, timedelta, timezone

from app.database import engine, Base, SessionLocal
from app.models.models import (
    User, Transaction, BudgetCategory, HabitStreak,
    MoodLog, WellbeingScore, CategoryType, MoodType,
    PurchaseMood, PurchaseMoodType, RecurringPayment,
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

# ── Profile: GOOD spender ─────────────────────────────────────────────────
MONTHS_GOOD = [
    (2025, 11, "november", 4, 1, 1, 0.1),
    (2025, 12, "december", 4, 1, 2, 0.15),
    (2026, 1,  "january",  4, 0, 1, 0.05),
    (2026, 2,  "february", 4, 1, 1, 0.1),
    (2026, 3,  "march",    4, 0, 1, 0.05),
    (2026, 4,  "april",    2, 0, 0, 0.0),
]

MOOD_PROFILES_GOOD = {
    "november": ["good", "great", "good", "good"],
    "december": ["good", "good", "great", "great"],
    "january":  ["great", "good", "good", "great"],
    "february": ["great", "great", "good", "great"],
    "march":    ["great", "great", "great", "good"],
    "april":    ["great", "great"],
}

FIXED_GOOD = [
    ("Chirie apartament", "rent", 1500, True, None),
    ("Digi Internet",     "utilities", 45, True, None),
    ("Orange Abonament",  "utilities", 30, True, None),
    ("Netflix",           "entertainment", 32, True, None),
    ("Sala fitness",      "health", 120, True, None),
    ("Economii lunare",   "savings", 600, True, None),
]

EXTRAS_GOOD = {
    "december": [("Cadou Crăciun familie", "shopping", 300, "good")],
    "february": [("Cina în oraș Valentine's", "food", 120, "great")],
}

# ── Profile: BAD spender ──────────────────────────────────────────────────
MONTHS_BAD = [
    (2025, 11, "november", 2, 8, 5, 0.9),
    (2025, 12, "december", 2, 9, 6, 1.0),
    (2026, 1,  "january",  2, 7, 5, 0.85),
    (2026, 2,  "february", 2, 8, 5, 0.9),
    (2026, 3,  "march",    2, 7, 4, 0.8),
    (2026, 4,  "april",    1, 5, 3, 0.7),
]

MOOD_PROFILES_BAD = {
    "november": ["bad", "terrible", "bad", "neutral", "bad", "terrible"],
    "december": ["bad", "terrible", "bad", "bad", "neutral", "terrible", "bad"],
    "january":  ["terrible", "bad", "bad", "terrible", "bad"],
    "february": ["bad", "terrible", "bad", "bad"],
    "march":    ["bad", "neutral", "bad", "bad", "terrible"],
    "april":    ["bad", "terrible"],
}

FIXED_BAD = [
    ("Chirie apartament", "rent", 2200, True, None),
    ("Digi Internet + TV", "utilities", 80, True, None),
    ("Netflix",            "entertainment", 45, True, None),
    ("HBO Max",            "entertainment", 39, True, None),
    ("Disney+",            "entertainment", 30, True, None),
    ("Spotify",            "entertainment", 25, True, None),
]

EXTRAS_BAD = {
    "november": [
        ("Zara - haine", "shopping", 580, "neutral"),
        ("Elefant - gadget", "shopping", 750, "bad"),
        ("Bar Centrul Vechi", "entertainment", 310, "bad"),
        ("eMAG - telefon nou", "shopping", 4200, "great"),
    ],
    "december": [
        ("Black Friday shopping binge", "shopping", 1800, "good"),
        ("Cadouri Crăciun last minute", "shopping", 900, "bad"),
        ("Revelion VIP", "entertainment", 600, "great"),
        ("H&M compulsiv", "shopping", 450, "neutral"),
    ],
    "january": [
        ("eMAG - laptop gaming", "shopping", 5500, "happy"),
        ("Livrare alcool", "food", 180, "bad"),
        ("PC Garage - upgrade", "shopping", 800, "neutral"),
    ],
    "february": [
        ("Cadou scump Valentine's", "shopping", 700, "good"),
        ("Restaurant de lux", "food", 400, "great"),
        ("Zara - haineshopping", "shopping", 620, "neutral"),
    ],
    "march": [
        ("Altex binge", "shopping", 1200, "neutral"),
        ("Comenzi food zilnic", "food", 250, "bad"),
    ],
    "april": [
        ("Steam bundle impulsiv", "entertainment", 380, "bad"),
    ],
}

# ── Profile: NEUTRAL spender ──────────────────────────────────────────────
MONTHS_NEUTRAL = [
    (2025, 11, "november", 3, 3, 2, 0.4),
    (2025, 12, "december", 4, 4, 3, 0.6),
    (2026, 1,  "january",  3, 2, 2, 0.25),
    (2026, 2,  "february", 3, 2, 2, 0.35),
    (2026, 3,  "march",    3, 2, 2, 0.2),
    (2026, 4,  "april",    2, 1, 1, 0.15),
]

MOOD_PROFILES_NEUTRAL = {
    "november": ["neutral", "good", "neutral", "bad", "good"],
    "december": ["neutral", "good", "neutral", "good", "neutral"],
    "january":  ["neutral", "neutral", "good", "neutral"],
    "february": ["good", "neutral", "good", "neutral"],
    "march":    ["good", "neutral", "good", "good"],
    "april":    ["neutral", "good"],
}

FIXED_NEUTRAL = [
    ("Chirie apartament", "rent", 1600, True, None),
    ("Digi Internet",      "utilities", 50, True, None),
    ("Orange Abonament",   "utilities", 35, True, None),
    ("Netflix",            "entertainment", 40, True, None),
    ("Sala fitness",       "health", 100, True, None),
]

EXTRAS_NEUTRAL = {
    "november": [("Zara - haine toamnă", "shopping", 220, "neutral")],
    "december": [
        ("Cadou Crăciun", "shopping", 300, "good"),
        ("Cumpărături festive online", "shopping", 180, "neutral"),
    ],
    "february": [("Cadou Valentine's Day", "shopping", 150, "good")],
    "march":    [("Dr. Max farmacie", "health", 70, "neutral")],
}


def create_transactions(db, user_id):
    """Generate 6 months of transactions for the original demo user."""
    return _build_transactions(db, user_id, MONTHS, FIXED_MONTHLY, UNPLANNED_EXTRAS)


def _build_transactions(db, user_id, months_cfg, fixed_monthly, extras, mood_profiles=None):
    """Generic transaction builder used by all profiles."""
    all_txs = []

    for year, month, name, n_grocery, n_delivery, n_rides, chaos in months_cfg:
        # Fixed monthly expenses (day 1-5)
        for desc, cat, amount, planned, mood in fixed_monthly:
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
        month_extras = extras.get(name, [])
        for desc, cat, amount, mood in month_extras:
            # guard: mood must be a valid MoodType value
            safe_mood = mood if mood in ("great", "good", "neutral", "bad", "terrible") else "neutral"
            variation = round(amount * random.uniform(0.9, 1.1), 2)
            tx = Transaction(
                user_id=user_id,
                amount=variation,
                description=desc,
                category=CategoryType(cat),
                date=rand_date(year, month, 8, 26),
                mood=MoodType(safe_mood),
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


def create_mood_logs(db, user_id, months_cfg=None, mood_profiles_cfg=None):
    """Generate mood logs over 6 months."""
    months_cfg = months_cfg or MONTHS
    mood_profiles_cfg = mood_profiles_cfg or MOOD_PROFILES
    for year, month, name, *_ in months_cfg:
        moods = mood_profiles_cfg.get(name, ["neutral"])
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


def create_wellbeing_scores(db, user_id, transactions, monthly_budget=4500.0, months_cfg=None, mood_profiles_cfg=None):
    """Compute and store weekly wellbeing scores."""
    mood_map = {"terrible": 1, "bad": 2, "neutral": 3, "good": 4, "great": 5}
    months_cfg = months_cfg or MONTHS
    mood_profiles_cfg = mood_profiles_cfg or MOOD_PROFILES

    for year, month, name, *_ in months_cfg:
        monthly_txs = [
            t for t in transactions
            if t.date.month == month and t.date.year == year and not t.is_pending
        ]
        total_spent = sum(t.amount for t in monthly_txs)
        total_bundled = sum(t.bundled_savings for t in monthly_txs)

        moods = mood_profiles_cfg.get(name, ["neutral"])
        mood_avg = sum(mood_map.get(m, 3) for m in moods) / len(moods)

        # Streak increases over time (story: user improves)
        month_index = months_cfg.index((year, month, name, *_[0:]))
        streak = max(0, (month_index - 1) * 5 + random.randint(0, 4))

        result = compute_wellbeing_score(
            total_spent=total_spent,
            monthly_budget=monthly_budget,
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


BUDGET_LIMITS_DEFAULT = [
    (CategoryType.rent,          1800),
    (CategoryType.food,           800),
    (CategoryType.transport,      200),
    (CategoryType.entertainment,  300),
    (CategoryType.health,         200),
    (CategoryType.shopping,       400),
    (CategoryType.utilities,      150),
    (CategoryType.savings,        800),
    (CategoryType.other,           50),
]

BUDGET_LIMITS_GOOD = [
    (CategoryType.rent,          1500),
    (CategoryType.food,           600),
    (CategoryType.transport,      100),
    (CategoryType.entertainment,  100),
    (CategoryType.health,         150),
    (CategoryType.shopping,       150),
    (CategoryType.utilities,      100),
    (CategoryType.savings,        700),
    (CategoryType.other,           50),
]

BUDGET_LIMITS_BAD = [
    (CategoryType.rent,          2200),
    (CategoryType.food,           500),
    (CategoryType.transport,      200),
    (CategoryType.entertainment,  300),
    (CategoryType.health,         100),
    (CategoryType.shopping,       500),
    (CategoryType.utilities,      100),
    (CategoryType.savings,        200),
    (CategoryType.other,           50),
]

BUDGET_LIMITS_NEUTRAL = [
    (CategoryType.rent,          1600),
    (CategoryType.food,           700),
    (CategoryType.transport,      150),
    (CategoryType.entertainment,  200),
    (CategoryType.health,         120),
    (CategoryType.shopping,       300),
    (CategoryType.utilities,      100),
    (CategoryType.savings,        400),
    (CategoryType.other,           50),
]


def create_budget_categories(db, user_id, limits=None):
    """Set budget limits for the last 6 months."""
    if limits is None:
        limits = BUDGET_LIMITS_DEFAULT
    now = datetime.now()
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
        last_check_date=datetime.now(),
        total_days_on_budget=89,
    )
    db.add(streak)
    db.commit()


# ── Recurring payments per profile ───────────────────────────────────────
RECURRING_DEFAULT = [
    # (description, category, amount, day_of_month)
    ("Chirie apartament Titan", "rent",          1800, 1),
    ("Digi Internet + TV",      "utilities",       55, 2),
    ("Orange Abonament",        "utilities",       35, 3),
    ("Netflix Premium",         "entertainment",   45, 5),
    ("Spotify Premium",         "entertainment",   25, 5),
    ("World Class Sala",        "health",          149, 10),
]

RECURRING_GOOD = [
    ("Chirie apartament",       "rent",          1500, 1),
    ("Digi Internet",           "utilities",       45, 2),
    ("Orange Abonament",        "utilities",       30, 3),
    ("Netflix",                 "entertainment",   32, 5),
    ("Sala fitness",            "health",          120, 10),
    ("Economii automate ING",   "savings",         600, 1),
]

RECURRING_BAD = [
    ("Chirie apartament",       "rent",          2200, 1),
    ("Digi Internet + TV",      "utilities",       80, 2),
    ("Netflix",                 "entertainment",   45, 5),
    ("HBO Max",                 "entertainment",   39, 5),
    ("Disney+",                 "entertainment",   30, 5),
    ("Spotify",                 "entertainment",   25, 5),
]

RECURRING_NEUTRAL = [
    ("Chirie apartament",       "rent",          1600, 1),
    ("Digi Internet",           "utilities",       50, 2),
    ("Orange Abonament",        "utilities",       35, 3),
    ("Netflix",                 "entertainment",   40, 5),
    ("Sala fitness",            "health",          100, 10),
]


def create_recurring_payments(db, user_id, items):
    """Seed recurring payment definitions for a user."""
    for desc, cat, amount, day in items:
        rp = RecurringPayment(
            user_id=user_id,
            description=desc,
            amount=amount,
            category=CategoryType(cat),
            day_of_month=day,
            is_active=True,
        )
        db.add(rp)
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

    # ── Original demo user ────────────────────────────────────────────────
    existing = db.query(User).filter(User.email == "demo@paylo.ro").first()
    if not existing:
        print("🌱 Seeding original demo user...")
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
        txs = create_transactions(db, user.id)
        create_pending_transactions(db, user.id)
        create_mood_logs(db, user.id)
        create_wellbeing_scores(db, user.id, txs)
        create_budget_categories(db, user.id)
        create_recurring_payments(db, user.id, RECURRING_DEFAULT)
        create_habit_streak(db, user.id)
        create_purchase_moods(db, user.id, txs)
        print(f"   ✅ demo@paylo.ro / demo123 ({len(txs)} tranzacții)")
    else:
        u = db.query(User).filter(User.email == "demo@paylo.ro").first()
        if u and db.query(RecurringPayment).filter(RecurringPayment.user_id == u.id).count() == 0:
            create_recurring_payments(db, u.id, RECURRING_DEFAULT)
            print("   ✅ demo: recurring payments added")
        if u:
            s = db.query(HabitStreak).filter(HabitStreak.user_id == u.id).first()
            if s:
                s.current_streak = 14; s.longest_streak = 21; s.total_days_on_budget = 89
                s.last_check_date = datetime.now(timezone.utc)
                db.commit()
        print("⚠️  demo@paylo.ro already exists. Streak refreshed.")

    # ── demo_good — economisitor disciplinat ──────────────────────────────
    if not db.query(User).filter(User.email == "demo_good@paylo.ro").first():
        print("🌱 Seeding demo_good...")
        u = User(
            email="demo_good@paylo.ro",
            hashed_password=get_password_hash("demo123"),
            full_name="Andrei Popa",
            monthly_budget=3500.0,
            savings_goal=700.0,
            financial_values="siguranta financiara, familie, investitii",
            stress_triggers="cheltuieli neasteptate, datorii",
            main_goal="save_more",
            strict_level=5,
            fomo_score=12,
            fomo_type="minimal",
        )
        db.add(u)
        db.commit()
        db.refresh(u)
        txs = _build_transactions(db, u.id, MONTHS_GOOD, FIXED_GOOD, EXTRAS_GOOD)
        create_mood_logs(db, u.id, MONTHS_GOOD, MOOD_PROFILES_GOOD)
        create_wellbeing_scores(db, u.id, txs, monthly_budget=3500.0,
                                months_cfg=MONTHS_GOOD, mood_profiles_cfg=MOOD_PROFILES_GOOD)
        create_budget_categories(db, u.id, BUDGET_LIMITS_GOOD)
        create_recurring_payments(db, u.id, RECURRING_GOOD)
        streak = HabitStreak(user_id=u.id, current_streak=42, longest_streak=55,
                             last_check_date=datetime.now(),
                             total_days_on_budget=160)
        db.add(streak)
        db.commit()
        print(f"   ✅ demo_good@paylo.ro / demo123 ({len(txs)} tranzacții)")
    else:
        u = db.query(User).filter(User.email == "demo_good@paylo.ro").first()
        needs_budget = db.query(BudgetCategory).filter(BudgetCategory.user_id == u.id).count() == 0
        needs_recurring = db.query(RecurringPayment).filter(RecurringPayment.user_id == u.id).count() == 0
        if needs_budget:
            create_budget_categories(db, u.id, BUDGET_LIMITS_GOOD)
            print("   ✅ demo_good: budget categories added")
        if needs_recurring:
            create_recurring_payments(db, u.id, RECURRING_GOOD)
            print("   ✅ demo_good: recurring payments added")
        s = db.query(HabitStreak).filter(HabitStreak.user_id == u.id).first()
        if s:
            s.current_streak = 42; s.longest_streak = 55; s.total_days_on_budget = 160
            s.last_check_date = datetime.now(timezone.utc)
            db.commit()
        if not needs_budget and not needs_recurring:
            print("⚠️  demo_good@paylo.ro already exists. Streak refreshed.")

    # ── demo_bad — cheltuitor impulsiv ────────────────────────────────────
    if not db.query(User).filter(User.email == "demo_bad@paylo.ro").first():
        print("🌱 Seeding demo_bad...")
        u = User(
            email="demo_bad@paylo.ro",
            hashed_password=get_password_hash("demo123"),
            full_name="Maria Ionescu",
            monthly_budget=4000.0,
            savings_goal=200.0,
            financial_values="experienta, distractie, cumparaturi",
            stress_triggers="plictiseala, stres la munca, reclame online",
            main_goal="control_impulse",
            strict_level=1,
            fomo_score=88,
            fomo_type="intense",
        )
        db.add(u)
        db.commit()
        db.refresh(u)
        txs = _build_transactions(db, u.id, MONTHS_BAD, FIXED_BAD, EXTRAS_BAD)
        create_mood_logs(db, u.id, MONTHS_BAD, MOOD_PROFILES_BAD)
        create_wellbeing_scores(db, u.id, txs, monthly_budget=4000.0,
                                months_cfg=MONTHS_BAD, mood_profiles_cfg=MOOD_PROFILES_BAD)
        create_budget_categories(db, u.id, BUDGET_LIMITS_BAD)
        create_recurring_payments(db, u.id, RECURRING_BAD)
        streak = HabitStreak(user_id=u.id, current_streak=1, longest_streak=4,
                             last_check_date=datetime.now(),
                             total_days_on_budget=12)
        db.add(streak)
        db.commit()
        create_purchase_moods(db, u.id, txs)
        print(f"   ✅ demo_bad@paylo.ro / demo123 ({len(txs)} tranzacții)")
    else:
        u = db.query(User).filter(User.email == "demo_bad@paylo.ro").first()
        needs_budget = db.query(BudgetCategory).filter(BudgetCategory.user_id == u.id).count() == 0
        needs_recurring = db.query(RecurringPayment).filter(RecurringPayment.user_id == u.id).count() == 0
        if needs_budget:
            create_budget_categories(db, u.id, BUDGET_LIMITS_BAD)
            print("   ✅ demo_bad: budget categories added")
        if needs_recurring:
            create_recurring_payments(db, u.id, RECURRING_BAD)
            print("   ✅ demo_bad: recurring payments added")
        s = db.query(HabitStreak).filter(HabitStreak.user_id == u.id).first()
        if s:
            s.current_streak = 1; s.longest_streak = 4; s.total_days_on_budget = 12
            s.last_check_date = datetime.now(timezone.utc)
            db.commit()
        if not needs_budget and not needs_recurring:
            print("⚠️  demo_bad@paylo.ro already exists. Streak refreshed.")

    # ── demo_neutral — cheltuitor mediu ───────────────────────────────────
    if not db.query(User).filter(User.email == "demo_neutral@paylo.ro").first():
        print("🌱 Seeding demo_neutral...")
        u = User(
            email="demo_neutral@paylo.ro",
            hashed_password=get_password_hash("demo123"),
            full_name="Ion Constantin",
            monthly_budget=4000.0,
            savings_goal=400.0,
            financial_values="stabilitate, experienta, familie",
            stress_triggers="facturi neasteptate, comparatii sociale",
            main_goal="track_spending",
            strict_level=3,
            fomo_score=45,
            fomo_type="moderate",
        )
        db.add(u)
        db.commit()
        db.refresh(u)
        txs = _build_transactions(db, u.id, MONTHS_NEUTRAL, FIXED_NEUTRAL, EXTRAS_NEUTRAL)
        create_mood_logs(db, u.id, MONTHS_NEUTRAL, MOOD_PROFILES_NEUTRAL)
        create_wellbeing_scores(db, u.id, txs, monthly_budget=4000.0,
                                months_cfg=MONTHS_NEUTRAL, mood_profiles_cfg=MOOD_PROFILES_NEUTRAL)
        create_budget_categories(db, u.id, BUDGET_LIMITS_NEUTRAL)
        create_recurring_payments(db, u.id, RECURRING_NEUTRAL)
        streak = HabitStreak(user_id=u.id, current_streak=8, longest_streak=14,
                             last_check_date=datetime.now(),
                             total_days_on_budget=65)
        db.add(streak)
        db.commit()
        print(f"   ✅ demo_neutral@paylo.ro / demo123 ({len(txs)} tranzacții)")
    else:
        u = db.query(User).filter(User.email == "demo_neutral@paylo.ro").first()
        needs_budget = db.query(BudgetCategory).filter(BudgetCategory.user_id == u.id).count() == 0
        needs_recurring = db.query(RecurringPayment).filter(RecurringPayment.user_id == u.id).count() == 0
        if needs_budget:
            create_budget_categories(db, u.id, BUDGET_LIMITS_NEUTRAL)
            print("   ✅ demo_neutral: budget categories added")
        if needs_recurring:
            create_recurring_payments(db, u.id, RECURRING_NEUTRAL)
            print("   ✅ demo_neutral: recurring payments added")
        s = db.query(HabitStreak).filter(HabitStreak.user_id == u.id).first()
        if s:
            s.current_streak = 8; s.longest_streak = 14; s.total_days_on_budget = 65
            s.last_check_date = datetime.now(timezone.utc)
            db.commit()
        if not needs_budget and not needs_recurring:
            print("⚠️  demo_neutral@paylo.ro already exists. Streak refreshed.")

    db.close()
    print("\n🎉 Seed complete!")
    print("   demo@paylo.ro       / demo123  — profil mix")
    print("   demo_good@paylo.ro  / demo123  — economisitor disciplinat ✅")
    print("   demo_bad@paylo.ro   / demo123  — cheltuitor impulsiv ❌")
    print("   demo_neutral@paylo.ro / demo123 — cheltuitor mediu ⚖️")


if __name__ == "__main__":
    seed()
