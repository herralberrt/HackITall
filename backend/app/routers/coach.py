from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from openai import OpenAI
from datetime import datetime

from app.database import get_db
from app.models.models import Transaction, User, WellbeingScore, HabitStreak
from app.services.auth_service import get_current_user
from app.config import settings

router = APIRouter()
client = OpenAI(api_key=settings.OPENAI_API_KEY)


class ChatRequest(BaseModel):
    message: str


def build_system_prompt(user: User, summary: dict, streak: int, wellbeing_score: float) -> str:
    return f"""Ești FinWell Coach, un asistent financiar personal prietenos și empatic, integrat în aplicația FinWell (inspirată de ING Mobile).

Datele utilizatorului {user.full_name}:
- Buget lunar: {user.monthly_budget} RON
- Obiectiv economii: {user.savings_goal} RON/lună  
- Cheltuieli luna aceasta: {summary.get('total_spent', 0)} RON
- Buget rămas: {summary.get('remaining', 0)} RON
- Streak curent (zile în buget): {streak} zile
- Wellbeing Score: {wellbeing_score}/100
- Cheltuieli pe categorii: {summary.get('by_category', {})}

Reguli:
1. Răspunde ÎNTOTDEAUNA în română
2. Fii scurt și concis (max 3-4 propoziții)
3. Oferă ÎNTOTDEAUNA o alternativă concretă când discuți o cheltuială
4. Fii empatic, nu judeca — înțelege că stresul financiar afectează wellbeing-ul
5. Dacă utilizatorul e aproape de depășirea bugetului, atenționează-l blând
6. Sugerează alternative mai ieftine cu prețuri reale din România
7. Conectează deciziile financiare cu starea de bine (wellbeing spectrum)

Exemplu ton: "Poți cumpăra asta, dar îți afectează obiectivul de economisire cu 15%. Vrei o variantă mai ieftină?"
"""


@router.post("/")
def chat_with_coach(
    req: ChatRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    now = datetime.now()
    transactions = db.query(Transaction).filter(
        Transaction.user_id == current_user.id,
        Transaction.is_pending == False,
    ).all()

    monthly = [t for t in transactions if t.date.month == now.month and t.date.year == now.year]
    total_spent = sum(t.amount for t in monthly)
    by_category = {}
    for t in monthly:
        cat = t.category.value if t.category else "other"
        by_category[cat] = by_category.get(cat, 0) + t.amount

    summary = {
        "total_spent": round(total_spent, 2),
        "remaining": round(current_user.monthly_budget - total_spent, 2),
        "by_category": {k: round(v, 2) for k, v in by_category.items()},
    }

    streak_obj = db.query(HabitStreak).filter(HabitStreak.user_id == current_user.id).first()
    streak = streak_obj.current_streak if streak_obj else 0

    last_score = db.query(WellbeingScore).filter(
        WellbeingScore.user_id == current_user.id
    ).order_by(WellbeingScore.date.desc()).first()
    wellbeing_score = last_score.score if last_score else 50.0

    system_prompt = build_system_prompt(current_user, summary, streak, wellbeing_score)

    response = client.chat.completions.create(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": req.message},
        ],
        max_tokens=300,
        temperature=0.7,
    )

    return {"reply": response.choices[0].message.content}
