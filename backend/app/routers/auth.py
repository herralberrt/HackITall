from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr
from typing import Optional

from app.database import get_db
from app.models.models import User, HabitStreak, BudgetChangeLog
from app.services.auth_service import (
    verify_password, get_password_hash, create_access_token, get_current_user
)
from app.config import settings

router = APIRouter()


class UserCreate(BaseModel):
    email: EmailStr
    password: str
    full_name: str
    monthly_budget: float = 3000.0
    savings_goal: float = 500.0
    financial_values: Optional[str] = None
    stress_triggers: Optional[str] = None
    main_goal: Optional[str] = None
    strict_level: int = 3


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    monthly_budget: float
    savings_goal: float
    financial_values: Optional[str] = None
    stress_triggers: Optional[str] = None
    main_goal: Optional[str] = None
    strict_level: int = 3
    fomo_score: Optional[int] = None
    fomo_type: Optional[str] = None

    class Config:
        from_attributes = True


class Token(BaseModel):
    access_token: str
    token_type: str
    user: UserOut


@router.post("/register", response_model=Token)
def register(user_data: UserCreate, db: Session = Depends(get_db)):
    existing = db.query(User).filter(User.email == user_data.email).first()
    if existing:
        raise HTTPException(status_code=400, detail="Email already registered")

    hashed = get_password_hash(user_data.password)
    user = User(
        email=user_data.email,
        hashed_password=hashed,
        full_name=user_data.full_name,
        monthly_budget=user_data.monthly_budget,
        savings_goal=user_data.savings_goal,
        financial_values=user_data.financial_values,
        stress_triggers=user_data.stress_triggers,
        main_goal=user_data.main_goal,
        strict_level=user_data.strict_level,
    )
    db.add(user)
    db.commit()
    db.refresh(user)

    streak = HabitStreak(user_id=user.id)
    db.add(streak)
    db.commit()

    token = create_access_token({"sub": user.email})
    return Token(access_token=token, token_type="bearer", user=UserOut.model_validate(user))


@router.post("/token", response_model=Token)
def login(form_data: OAuth2PasswordRequestForm = Depends(), db: Session = Depends(get_db)):
    user = db.query(User).filter(User.email == form_data.username).first()
    if not user or not verify_password(form_data.password, user.hashed_password):
        raise HTTPException(status_code=401, detail="Incorrect email or password")

    token = create_access_token({"sub": user.email})
    return Token(access_token=token, token_type="bearer", user=UserOut.model_validate(user))


@router.get("/me", response_model=UserOut)
def get_me(current_user: User = Depends(get_current_user)):
    return current_user


@router.put("/me/budget")
def update_budget(
    monthly_budget: float,
    savings_goal: float,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    def _log(field, old, new):
        if old != new:
            db.add(BudgetChangeLog(
                user_id=current_user.id, field=field,
                old_value=old, new_value=new,
                direction="increase" if new > old else "decrease",
            ))
    _log("monthly_budget", current_user.monthly_budget, monthly_budget)
    _log("savings_goal", current_user.savings_goal, savings_goal)
    current_user.monthly_budget = monthly_budget
    current_user.savings_goal = savings_goal
    db.commit()
    return {"message": "Budget updated"}


class OnboardingUpdate(BaseModel):
    financial_values: Optional[str] = None
    stress_triggers: Optional[str] = None
    main_goal: Optional[str] = None
    strict_level: Optional[int] = None
    monthly_budget: Optional[float] = None
    savings_goal: Optional[float] = None


@router.put("/me/onboarding", response_model=UserOut)
def update_onboarding(
    data: OnboardingUpdate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """Actualizează profilul complet: valori financiare, triggers, goal, nivel strictness."""
    if data.financial_values is not None:
        current_user.financial_values = data.financial_values
    if data.stress_triggers is not None:
        current_user.stress_triggers = data.stress_triggers
    if data.main_goal is not None:
        current_user.main_goal = data.main_goal
    if data.strict_level is not None:
        current_user.strict_level = max(1, min(5, data.strict_level))
    if data.monthly_budget is not None:
        current_user.monthly_budget = data.monthly_budget
    if data.savings_goal is not None:
        current_user.savings_goal = data.savings_goal
    db.commit()
    db.refresh(current_user)
    return current_user


@router.post("/demo", response_model=Token)
def demo_login(db: Session = Depends(get_db)):
    """Auto-login with the demo account for instant access."""
    user = db.query(User).filter(User.email == "demo@paylo.ro").first()
    if not user:
        raise HTTPException(status_code=404, detail="Demo user not found. Run seed.py first.")
    token = create_access_token({"sub": user.email})
    return Token(access_token=token, token_type="bearer", user=UserOut.model_validate(user))
