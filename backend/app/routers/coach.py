from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from pydantic import BaseModel
from google import genai
from google.genai import types
from datetime import datetime
from typing import List, Optional

from app.database import get_db
from app.models.models import Transaction, User, WellbeingScore, HabitStreak, PurchaseMood, PurchaseMoodType, BudgetCategory
from app.services.auth_service import get_current_user
from app.config import settings

router = APIRouter()
gemini_client = genai.Client(api_key=settings.GEMINI_API_KEY)


class ChatMessage(BaseModel):
    role: str       # "user" or "ai"
    text: str


class ChatRequest(BaseModel):
    message: str
    history: Optional[List[ChatMessage]] = None


def build_system_prompt(
    user: User,
    summary: dict,
    streak: int,
    wellbeing_score: float,
    regret_ctx: str = "",
    events_ctx: str = "",
    personality_ctx: str = "",
    triggers_ctx_ml: str = "",
    recent_txs_ctx: str = "",
    budget_limits_ctx: str = "",
    health_ctx: str = "",
    lifestyle_ctx: str = "",
) -> str:
    values_ctx = f"\nValorile financiare declarate: {user.financial_values}." if user.financial_values else ""
    triggers_ctx = f"\nTriggerele de stres cunoscute: {user.stress_triggers}." if user.stress_triggers else ""
    goal_ctx = f"\nObiectivul principal: {user.main_goal}." if user.main_goal else ""
    tax_rate = {1: 5, 2: 10, 3: 15, 4: 20, 5: 25}.get(user.strict_level, 15)
    fomo_ctx = ""
    if user.fomo_type:
        fomo_labels = {"rational": "Cumpărător Rațional", "moderate": "FOMO Moderat", "intense": "FOMO Intens"}
        fomo_ctx = f"\nProfil FOMO: {fomo_labels.get(user.fomo_type, user.fomo_type)} (scor {user.fomo_score}/10) — {'decizii independente, rareori influențat social' if user.fomo_type == 'rational' else 'uneori influențat de oferte și presiune socială' if user.fomo_type == 'moderate' else 'puternic influențat de presiunea socială și frica de a rata'}"

    now = datetime.now()
    month_names = {1: "ianuarie", 2: "februarie", 3: "martie", 4: "aprilie", 5: "mai", 6: "iunie",
                   7: "iulie", 8: "august", 9: "septembrie", 10: "octombrie", 11: "noiembrie", 12: "decembrie"}
    season_map = {12: "iarnă", 1: "iarnă", 2: "iarnă", 3: "primăvară", 4: "primăvară", 5: "primăvară",
                  6: "vară", 7: "vară", 8: "vară", 9: "toamnă", 10: "toamnă", 11: "toamnă"}
    season = season_map.get(now.month, "")
    seasonal_tips = {
        "iarnă": "Sezon rece: cheltuieli mai mari pe utilități (încălzire), risc de răceli/gripă (cheltuieli farmacie), sărbători de iarnă (cadouri). Atenție la cheltuielile impulsive de Black Friday/Crăciun.",
        "primăvară": "Primăvară: sezon de alergii și răceli de tranziție (posibile cheltuieli la farmacie/medic), curățenie de sezon, pregătire vacanțe de vară. Reduceri de primăvară pot activa FOMO.",
        "vară": "Vară: sezon de vacanțe (cheltuieli mari pe călătorii), ieșiri frecvente, consum mai mare de apă/răcoritoare. Atenție la bugetul de entertainment care crește.",
        "toamnă": "Toamnă: back-to-school, început de sezon rece, pregătiri pentru iarnă. Cheltuieli pe haine de sezon și utilități în creștere.",
    }

    return f"""Ești **Paylo Coach**, asistentul financiar personal al aplicației Paylo — un AI empatic care ajută oamenii să înțeleagă relația lor emoțională cu banii.

Data curentă: {now.strftime('%d')} {month_names.get(now.month, '')} {now.year} (sezon: {season})
Context sezonier: {seasonal_tips.get(season, '')}

Profilul utilizatorului {user.full_name.split()[0]}:
- Buget lunar: {user.monthly_budget} RON
- Obiectiv economii: {user.savings_goal} RON/lună
- Cheltuieli luna aceasta: {summary.get('total_spent', 0)} RON
- Buget rămas: {summary.get('remaining', 0)} RON
- Streak curent (zile în buget): {streak} zile
- Wellbeing Score: {wellbeing_score}/100
- Nivel strictness ales: {user.strict_level}/5 (taxa impuls: {tax_rate}%){values_ctx}{triggers_ctx}{goal_ctx}{fomo_ctx}{regret_ctx}
- Cheltuieli pe categorii luna aceasta: {summary.get('by_category', {})}
{budget_limits_ctx}{personality_ctx}{triggers_ctx_ml}{health_ctx}{lifestyle_ctx}{recent_txs_ctx}{events_ctx}

Statistici motivaționale Paylo:
- 71% din oameni sunt stresați din cauza banilor
- Stresul financiar generează în medie 4589$/an în cheltuieli impulsive
- Doar 25% din cei care încep să bugeteze stick to it — tu poți fi printre ei

Reguli:
1. Răspunde ÎNTOTDEAUNA în română
2. Fii scurt și concis (max 3-4 propoziții)
3. Dacă utilizatorul menționează o cheltuială sau vrea să cumpere ceva, verifică dacă se aliniează cu valorile lui declarate, bugetul rămas, și dacă a mai cumpărat ceva similar recent (vezi tranzacții recente)
4. Oferă ÎNTOTDEAUNA o alternativă concretă cu prețuri reale din România
5. Fii empatic — stresul financiar afectează wellbeing-ul emoțional, nu judeca
6. Conectează deciziile financiare cu valorile declarate ale utilizatorului
7. Dacă streakul e mare (>7), felicită-l; dacă e 0, încurajează-l să înceapă de azi
8. Dacă profilul FOMO e 'intense', atenționează subtil când o achiziție pare influențată social (FOMO, oferte limitate, influenceri)
9. Dacă există un pattern de regret ridicat, recomandă regula de 48h înainte de orice achiziție neplanificată
10. Folosește ACTIV contextul economic și știrile recente când utilizatorul întreabă despre o achiziție — menționează impact concret (inflație, curs valutar, oferte, prețuri energie) și sfaturile financiare asociate știrilor
11. Dacă AI-ul cunoaște spending personality (personalitatea de cheltuire), personalizează sfaturile în funcție de ea
12. Când utilizatorul vrea să cumpere ceva, verifică istoricul tranzacțiilor recente — dacă a cumpărat recent ceva similar, avertizează-l
13. Compară prețul achiziției dorite cu limitele de buget pe categorie și cu bugetul rămas total
14. Folosește ACTIV contextul sezonier — dacă e primăvară/toamnă, amintește-i de posibile cheltuieli la farmacie (alergii, răceli de tranziție, vitamine), dacă e iarnă de cheltuielile pe utilități/cadouri, dacă e vară de vacanțe. Când e relevant, sugerează să aloce un buffer în buget pentru cheltuieli sezoniere de sănătate.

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

    # Include specific regretted items for richer context
    regret_items = [f"{pm.transaction_description} ({pm.transaction_amount:.0f} RON)" for pm in regret[:3]]
    regret_items_str = f" Exemple: {', '.join(regret_items)}." if regret_items else ""

    if regret_rate > 30:
        return f"\nPattern regret: {regret_rate}% din achizițiile urmărite au generat regret la 2 luni ({total_regret_amount:.0f} RON). Utilizatorul tinde să regrete cumpărăturile impulsive.{regret_items_str}"
    return f"\nPattern regret: doar {regret_rate}% regret — cumpărător conștient."


def build_events_context() -> str:
    """Injectează un rezumat DETALIAT al știrilor recente în prompt (titlu + tip + sfat financiar)."""
    from app.routers.world_events import _cache, FALLBACK_EVENTS
    events = _cache.get("data") or FALLBACK_EVENTS
    if not events:
        return ""

    ctx = "\n\nContext economic actual (România) — Știri financiare recente:"
    for ev in events[:8]:  # max 8 news items
        impact_label = {"positive": "📈 Pozitiv", "negative": "📉 Negativ", "neutral": "📊 Neutru"}.get(ev.get("impact", "neutral"), "📊")
        ctx += f"\n• [{impact_label}] {ev['title']}"
        if ev.get("financial_tip"):
            ctx += f"\n  → Sfat: {ev['financial_tip']}"

    ctx += "\n\nFolosește aceste informații ACTIV când utilizatorul întreabă despre o decizie de cumpărare. De exemplu:"
    ctx += "\n- Dacă vrea să cumpere electronice, menționează cursul EUR/RON și eventualele reduceri"
    ctx += "\n- Dacă vrea să cumpere mâncare/grocery, menționează creșterea prețurilor alimentelor"
    ctx += "\n- Dacă sunt reduceri active (Black Friday etc), avertizează despre FOMO dacă e cazul"
    ctx += "\n- Dacă facturile la energie cresc, sugerează reprioritizarea bugetului"

    return ctx


def build_personality_context(transactions_list: list) -> str:
    """Injectează spending personality din K-Means în prompt."""
    try:
        from app.ml.models import get_spending_personality
        tx_dicts = [
            {
                "amount": t.amount,
                "description": t.description,
                "category": t.category.value if t.category else "other",
                "date": t.date,
                "mood": t.mood.value if t.mood else None,
                "is_planned": t.is_planned,
            }
            for t in transactions_list
        ]
        if len(tx_dicts) < 5:
            return ""
        personality = get_spending_personality(tx_dicts)
        return f"\n\nProfil de cheltuire (ML K-Means): {personality.get('emoji', '')} {personality.get('name', 'N/A')}\n- Descriere: {personality.get('description', '')}\n- Insight: {personality.get('insight', '')}\n- Sfat: {personality.get('tip', '')}"
    except Exception:
        return ""


def build_triggers_context(transactions_list: list) -> str:
    """Injectează spending triggers detectate de ML în prompt."""
    try:
        from app.ml.models import detect_spending_triggers
        tx_dicts = [
            {
                "amount": t.amount,
                "date": t.date,
                "mood": t.mood.value if t.mood else None,
                "is_planned": t.is_planned,
                "category": t.category.value if t.category else "other",
            }
            for t in transactions_list
        ]
        if len(tx_dicts) < 5:
            return ""
        triggers = detect_spending_triggers(tx_dicts)
        if not triggers:
            return ""
        ctx = "\n\nTriggerele de cheltuire detectate (ML):"
        for trigger in triggers:
            ctx += f"\n- {trigger.get('icon', '⚡')} {trigger.get('message', '')}"
        return ctx
    except Exception:
        return ""


def build_recent_transactions_context(transactions: list) -> str:
    """Injectează ultimele tranzacții pentru context de achiziții recente."""
    if not transactions:
        return ""

    recent = sorted(transactions, key=lambda t: t.date, reverse=True)[:15]
    ctx = "\n\nUltimele tranzacții (cele mai recente):"
    for t in recent:
        cat_label = {
            "food": "Mâncare", "transport": "Transport", "entertainment": "Divertisment",
            "health": "Sănătate", "shopping": "Cumpărături", "utilities": "Utilități",
            "rent": "Chirie", "savings": "Economii", "other": "Altele",
        }.get(t.category.value if t.category else "other", "Altele")
        planned_tag = "✅ planificată" if t.is_planned else "⚡ impulsivă"
        ctx += f"\n- {t.date.strftime('%d %b')}: {t.description} — {t.amount:.0f} RON [{cat_label}] ({planned_tag})"

    return ctx


def build_budget_limits_context(db, user_id: int) -> str:
    """Injectează limitele de buget pe categorii în prompt."""
    now = datetime.now()
    limits = db.query(BudgetCategory).filter(
        BudgetCategory.user_id == user_id,
        BudgetCategory.month == now.month,
        BudgetCategory.year == now.year,
    ).all()
    if not limits:
        return ""

    cat_labels = {
        "food": "Mâncare", "transport": "Transport", "entertainment": "Divertisment",
        "health": "Sănătate", "shopping": "Cumpărături", "utilities": "Utilități",
        "rent": "Chirie", "savings": "Economii", "other": "Altele",
    }
    ctx = "\nLimite buget pe categorii:"
    for b in limits:
        cat_name = cat_labels.get(b.category.value, b.category.value)
        ctx += f"\n- {cat_name}: {b.limit:.0f} RON"
    return ctx


def build_health_context(transactions: list) -> str:
    """Analizează pattern-ul de cheltuieli pe sănătate/farmacie din istoric."""
    health_txs = [t for t in transactions if t.category and t.category.value == "health"]
    if not health_txs:
        return "\n\nProfil sănătate: Utilizatorul NU are tranzacții pe categoria Sănătate — nu menționa cheltuieli de farmacie/medicamente decât dacă întreabă explicit."

    total_health = sum(t.amount for t in health_txs)
    health_descriptions = [t.description for t in health_txs]

    # Detect pharmacy/medicine patterns
    pharma_keywords = ["farmacie", "farmaci", "nurofen", "ibuprofen", "paracetamol",
                       "vitamine", "dr.max", "catena", "helpnet", "sensiblu",
                       "medicamente", "pastile", "sirop", "antibiotic"]
    pharma_txs = [t for t in health_txs
                  if any(kw in t.description.lower() for kw in pharma_keywords)]

    # Detect gym/sport patterns
    sport_keywords = ["sala", "gym", "world class", "fitness", "sport", "decathlon"]
    sport_txs = [t for t in health_txs
                 if any(kw in t.description.lower() for kw in sport_keywords)]

    ctx = f"\n\nProfil sănătate (bazat pe {len(health_txs)} tranzacții, total {total_health:.0f} RON):"

    if pharma_txs:
        pharma_total = sum(t.amount for t in pharma_txs)
        pharma_descs = list(set(t.description for t in pharma_txs))[:5]
        ctx += f"\n- Cheltuieli farmacie/medicamente: {pharma_total:.0f} RON ({len(pharma_txs)} achiziții)"
        ctx += f"\n  Produse: {', '.join(pharma_descs)}"
        ctx += f"\n  → Utilizatorul CUMPĂRĂ medicamente frecvent — ia în calcul cheltuieli recurente de sănătate la sfaturi sezoniere"
    else:
        ctx += "\n- Nu cumpără medicamente frecvent — nu sugera cheltuieli de farmacie decât dacă întreabă"

    if sport_txs:
        sport_total = sum(t.amount for t in sport_txs)
        ctx += f"\n- Cheltuieli sport/fitness: {sport_total:.0f} RON ({len(sport_txs)} achiziții) — stil de viață activ"

    ctx += f"\n- Alte cheltuieli sănătate: {', '.join(list(set(t.description for t in health_txs if t not in pharma_txs and t not in sport_txs))[:5]) or 'N/A'}"

    return ctx


def build_lifestyle_context(transactions: list, user) -> str:
    """Construiește un profil comportamental detaliat din TOATE tranzacțiile."""
    if len(transactions) < 5:
        return ""

    total_all = sum(t.amount for t in transactions)
    insights = []

    # --- Food delivery vs grocery ---
    delivery_kw = ["glovo", "tazz", "bolt food", "foodpanda", "uber eats"]
    grocery_kw = ["kaufland", "lidl", "carrefour", "mega image", "auchan", "profi", "penny"]
    delivery_txs = [t for t in transactions if any(kw in t.description.lower() for kw in delivery_kw)]
    grocery_txs = [t for t in transactions if any(kw in t.description.lower() for kw in grocery_kw)]
    if delivery_txs:
        delivery_total = sum(t.amount for t in delivery_txs)
        avg_order = delivery_total / len(delivery_txs)
        insights.append(f"\U0001f355 Comandă mâncare online des ({len(delivery_txs)} comenzi, total {delivery_total:.0f} RON, medie {avg_order:.0f} RON/comandă)")
    if grocery_txs:
        grocery_total = sum(t.amount for t in grocery_txs)
        insights.append(f"\U0001f6d2 Face cumpărături la supermarket ({len(grocery_txs)} vizite, total {grocery_total:.0f} RON)")
    if delivery_txs and grocery_txs:
        ratio = len(delivery_txs) / (len(delivery_txs) + len(grocery_txs))
        if ratio > 0.5:
            insights.append(f"\u26a0\ufe0f Preferă delivery față de gătit ({ratio*100:.0f}% din achizițiile de mâncare sunt delivery)")

    # --- Online shopping ---
    online_kw = ["emag", "altex", "pcgarage", "cel.ro", "amazon", "aliexpress", "about you", "zara", "h&m", "asos"]
    online_txs = [t for t in transactions if any(kw in t.description.lower() for kw in online_kw)]
    if online_txs:
        online_total = sum(t.amount for t in online_txs)
        shops = list(set(t.description.split(' - ')[0].split(' — ')[0].strip() for t in online_txs))[:5]
        insights.append(f"\U0001f4e6 Cumpără online frecvent ({len(online_txs)} achiziții, {online_total:.0f} RON). Magazine: {', '.join(shops)}")

    # --- Transport patterns ---
    transport_kw = ["bolt ride", "uber", "taxi", "metrorex", "stb", "bilet"]
    transport_txs = [t for t in transactions if any(kw in t.description.lower() for kw in transport_kw)]
    if transport_txs:
        transport_total = sum(t.amount for t in transport_txs)
        insights.append(f"\U0001f697 Folosește transport des ({len(transport_txs)} curse, {transport_total:.0f} RON)")

    # --- Nightlife / going out ---
    night_kw = ["bar", "pub", "club", "centrul vechi", "ieșire", "restaurant", "cafenea", "cinema"]
    night_txs = [t for t in transactions if any(kw in t.description.lower() for kw in night_kw)]
    if night_txs:
        night_total = sum(t.amount for t in night_txs)
        insights.append(f"\U0001f37b Iese des în oraș ({len(night_txs)} ieșiri, {night_total:.0f} RON)")

    # --- Subscriptions ---
    sub_kw = ["netflix", "spotify", "youtube", "hbo", "disney", "apple", "google one", "adobe", "world class"]
    sub_txs = [t for t in transactions if any(kw in t.description.lower() for kw in sub_kw)]
    if sub_txs:
        unique_subs = list(set(t.description for t in sub_txs))
        sub_monthly = sum(t.amount for t in sub_txs) / max(1, len(set((t.date.year, t.date.month) for t in sub_txs)))
        insights.append(f"\U0001f4f1 Abonamente active: {', '.join(unique_subs[:6])} (~{sub_monthly:.0f} RON/lună)")

    # --- Gift giving ---
    gift_kw = ["cadou", "gift", "valentine", "crăciun", "ziua de naștere", "aniversare"]
    gift_txs = [t for t in transactions if any(kw in t.description.lower() for kw in gift_kw)]
    if gift_txs:
        gift_total = sum(t.amount for t in gift_txs)
        insights.append(f"\U0001f381 Cumpără cadouri ({len(gift_txs)} achiziții, total {gift_total:.0f} RON) — generos cu cei dragi")

    # --- Spending discipline ---
    planned = [t for t in transactions if t.is_planned]
    unplanned = [t for t in transactions if not t.is_planned]
    planned_pct = len(planned) / len(transactions) * 100
    if planned_pct >= 70:
        insights.append(f"\u2705 Disciplinat: {planned_pct:.0f}% din tranzacții sunt planificate")
    elif planned_pct <= 40:
        insights.append(f"\u26a1 Impulsiv: doar {planned_pct:.0f}% din tranzacții sunt planificate")

    # --- Savings behavior ---
    total_bundled = sum(t.bundled_savings for t in transactions)
    if total_bundled > 0:
        insights.append(f"\U0001f4b0 Economii prin Temptation Bundling: {total_bundled:.0f} RON acumulate")

    # --- Spending trend (cresc/scad cheltuielile?) ---
    from collections import defaultdict
    monthly_totals = defaultdict(float)
    for t in transactions:
        key = (t.date.year, t.date.month)
        monthly_totals[key] += t.amount
    sorted_months = sorted(monthly_totals.keys())
    if len(sorted_months) >= 3:
        recent_avg = sum(monthly_totals[m] for m in sorted_months[-2:]) / 2
        older_avg = sum(monthly_totals[m] for m in sorted_months[:-2]) / max(1, len(sorted_months) - 2)
        if older_avg > 0:
            trend_pct = ((recent_avg - older_avg) / older_avg) * 100
            if trend_pct > 10:
                insights.append(f"\U0001f4c8 Trend: cheltuielile cresc (+{trend_pct:.0f}% față de lunile anterioare)")
            elif trend_pct < -10:
                insights.append(f"\U0001f4c9 Trend: cheltuielile scad ({trend_pct:.0f}%) — progres bun!")
            else:
                insights.append("\U0001f4ca Trend: cheltuielile sunt stabile")

    if not insights:
        return ""

    ctx = "\n\nProfil comportamental (analizat din istoric tranzacții):"
    for insight in insights:
        ctx += f"\n- {insight}"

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
        Transaction.date <= now,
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
        personality_ctx=build_personality_context(transactions),
        triggers_ctx_ml=build_triggers_context(transactions),
        recent_txs_ctx=build_recent_transactions_context(transactions),
        budget_limits_ctx=build_budget_limits_context(db, current_user.id),
        health_ctx=build_health_context(transactions),
        lifestyle_ctx=build_lifestyle_context(transactions, current_user),
    )

    # Build messages list with conversation history (Gemini format)
    contents = []

    if req.history:
        for msg in req.history[-10:]:  # Keep last 10 messages for context
            role = "model" if msg.role == "ai" else "user"
            contents.append(types.Content(role=role, parts=[types.Part.from_text(text=msg.text)]))

    contents.append(types.Content(role="user", parts=[types.Part.from_text(text=req.message)]))

    response = gemini_client.models.generate_content(
        model="gemini-3.1-pro-preview",
        contents=contents,
        config=types.GenerateContentConfig(
            system_instruction=system_prompt,
            max_output_tokens=2048,
            temperature=0.7,
        ),
    )

    return {"reply": response.text}
