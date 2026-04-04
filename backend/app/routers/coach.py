from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from openai import OpenAI
from datetime import datetime

from app.database import get_db
from app.models.models import Transaction, User, WellbeingScore, HabitStreak, PurchaseMood, PurchaseMoodType
from app.services.auth_service import get_current_user
from app.config import settings

router = APIRouter()
client = OpenAI(api_key=settings.OPENAI_API_KEY)


class ChatRequest(BaseModel):
    message: str


def build_system_prompt(user: User, summary: dict, streak: int, wellbeing_score: float, regret_ctx: str = "", events_ctx: str = "") -> str:
    values_ctx = f"\nValorile financiare declarate: {user.financial_values}." if user.financial_values else ""
    triggers_ctx = f"\nTriggerele de stres cunoscute: {user.stress_triggers}." if user.stress_triggers else ""
    goal_ctx = f"\nObiectivul principal: {user.main_goal}." if user.main_goal else ""
    tax_rate = {1: 5, 2: 10, 3: 15, 4: 20, 5: 25}.get(user.strict_level, 15)
    fomo_ctx = ""
    if user.fomo_type:
        fomo_labels = {"rational": "Cumpărător Rațional", "moderate": "FOMO Moderat", "intense": "FOMO Intens"}
        fomo_ctx = f"\nProfil FOMO: {fomo_labels.get(user.fomo_type, user.fomo_type)} (scor {user.fomo_score}/10) — {'decizii independente, rareori influențat social' if user.fomo_type == 'rational' else 'uneori influențat de oferte și presiune socială' if user.fomo_type == 'moderate' else 'puternic influențat de presiunea socială și frica de a rata'}"

    return f"""Ești **Paylo Coach**, asistentul financiar personal al aplicației Paylo — un AI empatic care ajută oamenii să înțeleagă relația lor emoțională cu banii.

Profilul utilizatorului {user.full_name.split()[0]}:
- Buget lunar: {user.monthly_budget} RON
- Obiectiv economii: {user.savings_goal} RON/lună
- Cheltuieli luna aceasta: {summary.get('total_spent', 0)} RON
- Buget rămas: {summary.get('remaining', 0)} RON
- Streak curent (zile în buget): {streak} zile
- Wellbeing Score: {wellbeing_score}/100
- Nivel strictness ales: {user.strict_level}/5 (taxa impuls: {tax_rate}%){values_ctx}{triggers_ctx}{goal_ctx}{fomo_ctx}{regret_ctx}{events_ctx}
- Cheltuieli pe categorii: {summary.get('by_category', {})}

Statistici motivaționale Paylo:
- 71% din oameni sunt stresați din cauza banilor
- Stresul financiar generează în medie 4589$/an în cheltuieli impulsive
- Doar 25% din cei care încep să bugeteze stick to it — tu poți fi printre ei

Reguli:
1. Răspunde ÎNTOTDEAUNA în română
2. Fii scurt și concis (max 3-4 propoziții)
3. Dacă utilizatorul menționează o cheltuială, verifică dacă se aliniază cu valorile lui declarate
4. Oferă ÎNTOTDEAUNA o alternativă concretă cu prețuri reale din România
5. Fii empatic — stresul financiar afectează wellbeing-ul emoțional, nu judeca
6. Conectează deciziile financiare cu valorile declarate ale utilizatorului
7. Dacă streakul e mare (>7), felicită-l; dacă e 0, încurajează-l să înceapă de azi
8. Dacă profilul FOMO e 'intense', atenționează subtil când o achiziție pare influențată social (FOMO, oferte limitate, influenceri)
9. Dacă există un pattern de regret ridicat, recomandă regula de 48h înainte de orice achiziție neplanificată
10. Dacă există context de știri financiare, menționează impactul relevant când e cazul (ex: inflație, dobânzi, prețuri energie)

Ton: ca un prieten bun care se pricepe la bani, nu ca un bancher.
"""


def build_regret_context(db, user_id: int) -> str:
    completed = db.query(PurchaseMood).filter(
        PurchaseMood.user_id == user_id,
        PurchaseMood.mood_at_followup != None,
    ).all()
    if not completed:
        return ""
    regret = [pm for pm in completed if pm.mood_at_followup in (PurchaseMoodType.disappointed, PurchaseMoodType.very_disappointed)]
    regret_rate = round(len(regret) / len(completed) * 100)
    total_regret_amount = sum(pm.transaction_amount for pm in regret)
    if regret_rate > 30:
        return f"\nPattern regret: {regret_rate}% din achizițiile urmărite au generat regret la 2 luni ({total_regret_amount:.0f} RON). Utilizatorul tinde să regrete cumpărăturile impulsive."
    return f"\nPattern regret: doar {regret_rate}% regret — cumpărător conștient."


def build_events_context() -> str:
    """Injectează un rezumat al știrilor recente în prompt."""
    from app.routers.world_events import _cache, FALLBACK_EVENTS
    events = _cache.get("data") or FALLBACK_EVENTS
    if not events:
        return ""
    negative = [ev["title"] for ev in events if ev.get("impact") == "negative"][:2]
    positive = [ev["title"] for ev in events if ev.get("impact") == "positive"][:2]
    ctx = "\nContext economic actual (România):"
    if negative:
        ctx += f"\n- Vești negative: {'; '.join(negative)}"
    if positive:
        ctx += f"\n- Vești pozitive: {'; '.join(positive)}"
    return ctx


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

    system_prompt = build_system_prompt(
        current_user, summary, streak, wellbeing_score,
        regret_ctx=build_regret_context(db, current_user.id),
        events_ctx=build_events_context(),
    )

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
