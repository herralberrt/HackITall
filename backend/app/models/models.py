from sqlalchemy import Column, Integer, String, Float, Boolean, DateTime, ForeignKey, Enum, Text
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import enum


class PurchaseMoodType(str, enum.Enum):
    very_happy = "very_happy"       # Foarte Fericit
    happy = "happy"                 # Fericit
    satisfied = "satisfied"         # Satisfăcut
    disappointed = "disappointed"   # Dezamăgit
    very_disappointed = "very_disappointed"  # Foarte Dezamăgit

from app.database import Base


class MoodType(str, enum.Enum):
    great = "great"
    good = "good"
    neutral = "neutral"
    bad = "bad"
    terrible = "terrible"


class CategoryType(str, enum.Enum):
    food = "food"
    transport = "transport"
    entertainment = "entertainment"
    health = "health"
    shopping = "shopping"
    utilities = "utilities"
    rent = "rent"
    savings = "savings"
    other = "other"


class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    email = Column(String, unique=True, index=True, nullable=False)
    hashed_password = Column(String, nullable=False)
    full_name = Column(String, nullable=False)
    monthly_budget = Column(Float, default=3000.0)
    savings_goal = Column(Float, default=500.0)
    # Onboarding values (Paylo feature)
    financial_values = Column(Text, nullable=True)       # ex: "familie, calatorii, siguranta"
    stress_triggers = Column(Text, nullable=True)         # ex: "oboseala, certuri, deadline-uri"
    main_goal = Column(String, nullable=True)             # ex: "economisire", "reducere datorii", "fond urgenta"
    # Progressive impulse tax (1=5%, 2=10%, 3=15%, 4=20%, 5=25%)
    strict_level = Column(Integer, default=3)
    # FOMO analysis
    fomo_score = Column(Integer, nullable=True)           # 0-10
    fomo_type = Column(String, nullable=True)             # "rational", "moderate", "intense"
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    transactions = relationship("Transaction", back_populates="owner")
    budget_categories = relationship("BudgetCategory", back_populates="owner")
    habit_streaks = relationship("HabitStreak", back_populates="owner")
    mood_logs = relationship("MoodLog", back_populates="owner")
    wellbeing_scores = relationship("WellbeingScore", back_populates="owner")
    purchase_moods = relationship("PurchaseMood", back_populates="owner")
    recurring_payments = relationship("RecurringPayment", back_populates="owner")


class Transaction(Base):
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    amount = Column(Float, nullable=False)
    description = Column(String, nullable=False)
    category = Column(Enum(CategoryType), default=CategoryType.other)
    date = Column(DateTime(timezone=True), server_default=func.now())
    mood = Column(Enum(MoodType), nullable=True)
    is_planned = Column(Boolean, default=True)
    # 24h enforcer
    is_pending = Column(Boolean, default=False)
    pending_until = Column(DateTime(timezone=True), nullable=True)
    # temptation bundling
    bundled_savings = Column(Float, default=0.0)

    owner = relationship("User", back_populates="transactions")


class BudgetCategory(Base):
    __tablename__ = "budget_categories"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    category = Column(Enum(CategoryType), nullable=False)
    limit = Column(Float, nullable=False)
    month = Column(Integer, nullable=False)
    year = Column(Integer, nullable=False)

    owner = relationship("User", back_populates="budget_categories")


class HabitStreak(Base):
    __tablename__ = "habit_streaks"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    current_streak = Column(Integer, default=0)
    longest_streak = Column(Integer, default=0)
    last_check_date = Column(DateTime(timezone=True), nullable=True)
    total_days_on_budget = Column(Integer, default=0)

    owner = relationship("User", back_populates="habit_streaks")


class MoodLog(Base):
    __tablename__ = "mood_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    mood = Column(Enum(MoodType), nullable=False)
    note = Column(Text, nullable=True)
    date = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", back_populates="mood_logs")


class WellbeingScore(Base):
    __tablename__ = "wellbeing_scores"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    score = Column(Float, nullable=False)
    budget_adherence = Column(Float, default=0.0)
    savings_progress = Column(Float, default=0.0)
    streak_bonus = Column(Float, default=0.0)
    mood_factor = Column(Float, default=0.0)
    date = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", back_populates="wellbeing_scores")


class PurchaseMood(Base):
    __tablename__ = "purchase_moods"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    transaction_id = Column(Integer, ForeignKey("transactions.id"), nullable=False)
    transaction_description = Column(String, nullable=False)
    transaction_amount = Column(Float, nullable=False)
    # Mood imediat după cumpărare
    mood_at_purchase = Column(Enum(PurchaseMoodType), nullable=False)
    purchased_at = Column(DateTime(timezone=True), server_default=func.now())
    # Mood follow-up la 2 luni
    mood_at_followup = Column(Enum(PurchaseMoodType), nullable=True)
    followup_due_at = Column(DateTime(timezone=True), nullable=False)
    followup_completed_at = Column(DateTime(timezone=True), nullable=True)

    owner = relationship("User", back_populates="purchase_moods")
    transaction = relationship("Transaction")


class BudgetChangeLog(Base):
    __tablename__ = "budget_change_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    # "monthly_budget", "savings_goal", or a CategoryType value
    field = Column(String, nullable=False)
    old_value = Column(Float, nullable=False)
    new_value = Column(Float, nullable=False)
    # "increase" or "decrease"
    direction = Column(String, nullable=False)
    changed_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User")


class RecurringPayment(Base):
    __tablename__ = "recurring_payments"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    description = Column(String, nullable=False)
    amount = Column(Float, nullable=False)
    category = Column(Enum(CategoryType), default=CategoryType.utilities)
    # Day of month (1-28) when payment is due
    day_of_month = Column(Integer, nullable=False, default=1)
    # Whether this recurring payment is still active
    is_active = Column(Boolean, default=True)
    # Last time this was auto-processed into a transaction
    last_processed = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())

    owner = relationship("User", back_populates="recurring_payments")
