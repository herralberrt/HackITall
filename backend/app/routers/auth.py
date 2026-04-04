from datetime import timedelta
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy.orm import Session
from pydantic import BaseModel, EmailStr

from app.database import get_db
from app.models.models import User, HabitStreak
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


class UserOut(BaseModel):
    id: int
    email: str
    full_name: str
    monthly_budget: float
    savings_goal: float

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
    current_user.monthly_budget = monthly_budget
    current_user.savings_goal = savings_goal
    db.commit()
    return {"message": "Budget updated"}


@router.post("/demo", response_model=Token)
def demo_login(db: Session = Depends(get_db)):
    """Auto-login with the demo account for instant access."""
    user = db.query(User).filter(User.email == "demo@finwell.ro").first()
    if not user:
        raise HTTPException(status_code=404, detail="Demo user not found. Run seed.py first.")
    token = create_access_token({"sub": user.email})
    return Token(access_token=token, token_type="bearer", user=UserOut.model_validate(user))
