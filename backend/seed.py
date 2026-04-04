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
    )
    db.add(user)
    db.commit()
    db.refresh(user)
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


if __name__ == "__main__":
    seed()
