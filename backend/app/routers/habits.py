from datetime import datetime, date, timezone
from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from google import genai
from google.genai import types

from app.database import get_db
from app.models.models import Transaction, HabitStreak, User
from app.services.auth_service import get_current_user
from app.config import settings

router = APIRouter()
_gemini_client = genai.Client(api_key=settings.GEMINI_API_KEY)


def _generate_streak_fail_message(user: User, lost_streak: int) -> str:
    """Generează un mesaj empatic de la Paylo Coach când streakul se rupe."""
    try:
        values_ctx = f"Valorile tale financiare: {user.financial_values}." if user.financial_values else ""
        goal_ctx = f"Obiectivul tău: {user.main_goal}." if user.main_goal else ""
        prompt = (
            f"Utilizatorul {user.first_name if hasattr(user, 'first_name') else user.full_name.split()[0]} "
            f"tocmai și-a pierdut un streak de {lost_streak} zile în buget. "
            f"{values_ctx} {goal_ctx} "
            f"Scrie un mesaj scurt (2-3 propoziții), empatic și motivant în română. "
            f"Nu judeca. Întreabă ce s-a întâmplat și oferă un sfat concret pentru a relua streakul mâine. "
            f"Tonul trebuie să fie ca al unui prieten, nu al unui bancher."
        )
        resp = _gemini_client.models.generate_content(
            model="gemini-3.1-pro-preview",
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction="Ești Paylo, un AI coach financiar empatic care vorbește în română.",
                max_output_tokens=150,
                temperature=0.8,
            ),
        )
        return resp.text
    except Exception:
        return f"Ai pierdut un streak de {lost_streak} zile, dar asta nu te definește. Ce s-a întâmplat azi? Mâine e o nouă șansă să reiei de la 0. 💪"


def update_streak(user: User, db: Session) -> tuple[HabitStreak, str | None]:
    """Returnează (streak, coach_message). coach_message e None dacă nu s-a rupt streakul."""
    streak = db.query(HabitStreak).filter(HabitStreak.user_id == user.id).first()
    if not streak:
        streak = HabitStreak(user_id=user.id)
        db.add(streak)

    today = date.today()
    now = datetime.now()
    coach_message = None

    monthly_txs = db.query(Transaction).filter(
        Transaction.user_id == user.id,
        Transaction.is_pending == False,
        Transaction.date <= datetime(today.year, today.month, today.day, 23, 59, 59),
    ).all()

    today_spent = sum(t.amount for t in monthly_txs if t.date.date() == today and not t.is_planned)
    daily_budget = user.monthly_budget / 30
    on_budget_today = today_spent <= daily_budget * 1.2

    last_date = streak.last_check_date.date() if streak.last_check_date else None

    if last_date != today:
        if on_budget_today:
            if last_date and (today - last_date).days == 1:
                # Zi consecutivă — incrementează
                streak.current_streak += 1
            elif not last_date:
                # Prima zi ever
                streak.current_streak = 1
            # Dacă gap > 1 zi dar user e în buget, păstrăm streak-ul actual
            streak.total_days_on_budget += 1
        else:
            # Streak FAIL — generează mesaj Coach
            if streak.current_streak >= 2:
                lost_streak = streak.current_streak
                coach_message = _generate_streak_fail_message(user, lost_streak)
            streak.current_streak = 0

        streak.last_check_date = datetime.now()
        streak.longest_streak = max(streak.longest_streak, streak.current_streak)
        db.commit()

    return streak, coach_message


@router.get("/")
def get_habit_streak(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    streak, coach_message = update_streak(current_user, db)

    milestones = [3, 7, 14, 30, 60, 100]
    next_milestone = next((m for m in milestones if m > streak.current_streak), None)

    return {
        "current_streak": streak.current_streak,
        "longest_streak": streak.longest_streak,
        "total_days_on_budget": streak.total_days_on_budget,
        "next_milestone": next_milestone,
        "days_to_milestone": (next_milestone - streak.current_streak) if next_milestone else 0,
        # Paylo feature: mesaj empatic când streakul se rupe
        "coach_message": coach_message,
        "streak_broken": coach_message is not None,
    }
