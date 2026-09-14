from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import Optional
import httpx
import asyncio
from datetime import datetime, timedelta
from pydantic import BaseModel

from app.database import get_db
from app.models.models import User, Transaction, CategoryType
from app.services.auth_service import get_current_user
from app.config import settings

router = APIRouter()

# Cache simplu în memorie — re-fetch la fiecare 30 minute
_cache: dict = {"data": None, "fetched_at": None}
CACHE_MINUTES = 30

# Știri custom adăugate manual
_custom_events: list = []

# ── Fallback știri hardcodate (România, Aprilie 2026) ──────────────────────
FALLBACK_EVENTS = [
    {
        "title": "BNR menține dobânda de politică monetară la 6.5%",
        "source": "BNR",
        "url": "https://www.bnr.ro",
        "published_at": "2026-04-02",
        "impact": "neutral",
        "category": "bnr",
        "financial_tip": "Dobânzile rămân ridicate — depozitele bancare oferă randamente bune acum. Verifică ofertele băncilor pentru economiile tale.",
    },
    {
        "title": "Inflația în România a scăzut la 4.8% în martie 2026",
        "source": "INS România",
        "url": "https://insse.ro",
        "published_at": "2026-04-03",
        "impact": "positive",
        "category": "inflatie",
        "financial_tip": "Inflația în scădere înseamnă că puterea ta de cumpărare se stabilizează. Moment bun să reevaluezi bugetul lunar.",
    },
    {
        "title": "Prețurile la energie electrică cresc cu 8% din mai 2026",
        "source": "ANRE",
        "url": "https://anre.ro",
        "published_at": "2026-04-01",
        "impact": "negative",
        "category": "energie",
        "financial_tip": "Pregătește-te pentru facturi mai mari la curent. Alocă un buffer de 50-100 RON în plus în bugetul de utilități.",
    },
    {
        "title": "Salariul minim brut crește la 4.050 RON din iulie 2026",
        "source": "Guvernul României",
        "url": "https://gov.ro",
        "published_at": "2026-03-28",
        "impact": "positive",
        "category": "job",
        "financial_tip": "Creșterea salariului minim poate impacta prețurile serviciilor. Bun moment să actualizezi obiectivul de economii.",
    },
    {
        "title": "Black Friday de primăvară: reduceri de până la 70% pe eMAG",
        "source": "eMAG",
        "url": "https://emag.ro",
        "published_at": "2026-04-04",
        "impact": "neutral",
        "category": "retail",
        "financial_tip": "Reducerile mari activează FOMO. Înainte să cumperi, întreabă-te: 'Aș cumpăra asta la preț normal?' Dacă nu, renunță.",
    },
    {
        "title": "Cursul EUR/RON atinge 5.12 — cel mai ridicat din 2025",
        "source": "BNR",
        "url": "https://www.bnr.ro",
        "published_at": "2026-04-03",
        "impact": "negative",
        "category": "valuta",
        "financial_tip": "Cursul ridicat scumpește importurile și vacanțele în afara UE. Dacă planifici o vacanță, rezervă acum la prețuri actuale.",
    },
    {
        "title": "Rata șomajului în România la minimul istoric: 2.9%",
        "source": "INS România",
        "url": "https://insse.ro",
        "published_at": "2026-04-02",
        "impact": "positive",
        "category": "job",
        "financial_tip": "Piața muncii e favorabilă. Moment bun să negociezi o mărire sau să explorezi oportunități mai bine plătite.",
    },
    {
        "title": "Prețurile alimentelor de bază cresc cu 6% față de aceeași perioadă a anului trecut",
        "source": "INS România",
        "url": "https://insse.ro",
        "published_at": "2026-04-01",
        "impact": "negative",
        "category": "inflatie",
        "financial_tip": "Alimentele sunt mai scumpe — consideră planificarea săptămânală a meniului și cumpărăturile cu listă pentru a reduce risipa.",
    },
]

IMPACT_ICONS = {"positive": "📈", "negative": "📉", "neutral": "📊"}
CATEGORY_LABELS = {
    "bnr": "Politică monetară",
    "inflatie": "Inflație",
    "energie": "Energie",
    "job": "Piața muncii",
    "retail": "Retail & Oferte",
    "valuta": "Curs valutar",
}


class CustomEventIn(BaseModel):
    title: str
    source: str = "Custom"
    url: str = ""
    impact: str = "neutral"
    category: str = "global"
    financial_tip: str = ""


async def _fetch_from_newsapi() -> list:
    """Fetch știri financiare globale de la NewsAPI.org."""
    if not settings.NEWS_API_KEY:
        return []
    try:
        async with httpx.AsyncClient(timeout=5.0) as client:
            resp = await client.get(
                "https://newsapi.org/v2/top-headlines",
                params={
                    "category": "business",
                    "language": "en",
                    "pageSize": 5,
                    "apiKey": settings.NEWS_API_KEY,
                },
            )
            if resp.status_code != 200:
                return []
            articles = resp.json().get("articles", [])
            return [
                {
                    "title": a.get("title", "").split(" - ")[0],
                    "source": a.get("source", {}).get("name", ""),
                    "url": a.get("url", ""),
                    "published_at": (a.get("publishedAt") or "")[:10],
                    "impact": "neutral",
                    "category": "global",
                    "financial_tip": "Urmărește această știre — piețele globale pot influența prețurile și dobânzile din România.",
                }
                for a in articles
                if a.get("title") and "[Removed]" not in a.get("title", "")
            ]
    except Exception:
        return []


async def _do_refresh():
    """Actualizează cache-ul cu știri live de la NewsAPI."""
    global _cache
    live = await _fetch_from_newsapi()
    _cache = {"data": FALLBACK_EVENTS + live, "fetched_at": datetime.utcnow()}


async def background_refresh_loop():
    """Task de fundal — refresh automat la fiecare 30 de minute."""
    # Prima rulare imediată la pornire
    await _do_refresh()
    while True:
        await asyncio.sleep(CACHE_MINUTES * 60)
        try:
            await _do_refresh()
        except Exception:
            pass


def _get_current_events() -> list:
    """Returnează lista completă de evenimente (cache + custom)."""
    base = _cache["data"] if _cache["data"] is not None else FALLBACK_EVENTS
    return base + _custom_events


def _get_personalized_tips(events: list, user: User, spending_categories: list) -> list:
    """Scorează și filtrează știrile după profilul și cheltuielile reale ale userului."""

    # Mapare: categoria cheltuielii -> categorii de stiri relevante
    CAT_RELEVANCE = {
        "food":          ["inflatie", "retail", "global"],
        "rent":          ["imobiliare", "bnr", "inflatie", "taxe"],
        "transport":     ["energie", "global", "taxe"],
        "entertainment": ["retail", "inflatie"],
        "health":        ["taxe", "salarii", "inflatie"],
        "shopping":      ["retail", "inflatie", "valuta", "crypto"],
        "utilities":     ["energie", "bnr", "inflatie"],
        "savings":       ["bnr", "bursa", "crypto", "inflatie", "valuta"],
        "other":         ["global", "inflatie"],
    }

    # Corelații suplimentare după profil
    goal_relevance = {
        "save_more":       ["bnr", "bursa", "inflatie"],
        "control_impulse": ["retail", "crypto"],
        "reduce_stress":   ["inflatie", "bnr", "taxe"],
        "track_spending":  ["inflatie", "retail", "energie"],
    }
    fomo_extra = ["retail", "crypto", "bursa"] if user.fomo_type == "intense" else []
    values_extra = []
    if user.financial_values:
        vals = user.financial_values.split(",")
        if "securitate" in vals: values_extra += ["bnr", "inflatie"]
        if "libertate" in vals:  values_extra += ["valuta", "crypto"]
        if "experiențe" in vals: values_extra += ["retail", "valuta"]

    # Construiește setul de categorii relevante pentru acest user
    relevant_cats = set()
    for sc in spending_categories:
        relevant_cats.update(CAT_RELEVANCE.get(sc, []))
    if user.main_goal:
        relevant_cats.update(goal_relevance.get(user.main_goal, []))
    relevant_cats.update(fomo_extra)
    relevant_cats.update(values_extra)
    # Știrile globale sunt mereu relevante
    relevant_cats.add("global")

    scored = []
    for ev in events:
        cat = ev.get("category", "global")
        score = 3 if cat in relevant_cats else 0
        # Boost: știri negative cu impact direct
        if ev.get("impact") == "negative" and cat in relevant_cats:
            score += 2
        # Boost FOMO alert
        if cat == "retail" and user.fomo_type == "intense":
            score += 3

        tip_text = ev["financial_tip"]

        # Mesaje personalizate contextuale
        if cat == "energie" and "utilities" in spending_categories:
            tip_text += " Tu cheltuiești deja pe utilități — mărește bugetul pentru această categorie."
        if cat == "retail" and user.fomo_type == "intense":
            tip_text = "FOMO Alert: " + tip_text
        if cat == "inflatie" and user.main_goal == "save_more":
            tip_text += " Cu inflația în mișcare, economiile în depozit cu dobândă fixă te protejează."
        if cat == "bnr" and "savings" in spending_categories:
            tip_text += " Dobânzile BNR afectează direct randamentul depozitelor tale."

        # Motivul relevanței
        reason = None
        for sc in spending_categories:
            if cat in CAT_RELEVANCE.get(sc, []):
                from app.models.models import CategoryType
                labels = {
                    "food": "Mâncare", "rent": "Chirie", "transport": "Transport",
                    "entertainment": "Divertisment", "health": "Sănătate",
                    "shopping": "Cumpărături", "utilities": "Utilități", "savings": "Economii",
                }
                reason = f"Relevant pentru cheltuielile tale de {labels.get(sc, sc)}"
                break
        if not reason and cat in fomo_extra:
            reason = "Relevant pentru profilul tău FOMO"
        if not reason and score > 0:
            reason = "Relevant pentru obiectivul tău financiar"

        scored.append({
            "event_title": ev["title"],
            "impact": ev["impact"],
            "tip": tip_text,
            "relevance_reason": reason,
            "score": score,
            "category": cat,
        })

    # Sortează descrescător după scor, returnează top 5 relevante (scor > 0 primele)
    scored.sort(key=lambda x: x["score"], reverse=True)
    top = [s for s in scored if s["score"] > 0][:5]
    if len(top) < 3:
        top = scored[:5]
    return top


@router.get("/")
async def get_world_events(
    current_user: User = Depends(get_current_user),
):
    """Returnează știrile financiare curente (local România + global live)."""
    now = datetime.utcnow()
    events = _get_current_events()

    return {
        "events": [
            {
                **ev,
                "impact_icon": IMPACT_ICONS.get(ev.get("impact", "neutral"), "📊"),
                "category_label": CATEGORY_LABELS.get(ev.get("category", ""), ev.get("category", "Global")),
                "is_custom": ev.get("is_custom", False),
            }
            for ev in events
        ],
        "source": "live+local" if settings.NEWS_API_KEY else "local",
        "updated_at": (_cache["fetched_at"] or now).isoformat(),
    }


@router.get("/insights")
async def get_personalized_insights(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Sfaturi personalizate pe baza știrilor + profilul și cheltuielile userului."""
    events = _get_current_events()

    # Categoriile pe care userul cheltuiește efectiv
    user_txs = db.query(Transaction).filter(
        Transaction.user_id == current_user.id,
        Transaction.is_pending == False,
        Transaction.date <= datetime.now(),
    ).all()
    spending_categories = list({t.category.value for t in user_txs if t.category})

    tips = _get_personalized_tips(events, current_user, spending_categories)

    # Sumarul de impact
    negative_count = sum(1 for ev in events if ev.get("impact") == "negative")
    positive_count = sum(1 for ev in events if ev.get("impact") == "positive")

    overall = (
        "favorabil" if positive_count > negative_count
        else "nefavorabil" if negative_count > positive_count
        else "neutru"
    )

    return {
        "overall_context": overall,
        "summary": f"Din {len(events)} știri financiare recente: {positive_count} pozitive, {negative_count} negative.",
        "personalized_tips": tips,
        "custom_events": [
            {"idx": i, **ev} for i, ev in enumerate(_custom_events)
        ],
        "fomo_alert": current_user.fomo_type == "intense" and any(
            ev.get("category") == "retail" for ev in events
        ),
    }


@router.get("/custom")
def list_custom_events(
    current_user: User = Depends(get_current_user),
):
    """Listează știrile adăugate manual."""
    return [{"idx": i, **ev} for i, ev in enumerate(_custom_events)]


@router.post("/custom", status_code=201)
def add_custom_event(
    payload: CustomEventIn,
    current_user: User = Depends(get_current_user),
):
    """Adaugă o știre personalizată."""
    ev = {
        "title": payload.title,
        "source": payload.source or "Custom",
        "url": payload.url or "",
        "published_at": datetime.utcnow().strftime("%Y-%m-%d"),
        "impact": payload.impact,
        "category": payload.category,
        "financial_tip": payload.financial_tip or "Știre adăugată manual.",
        "is_custom": True,
    }
    _custom_events.append(ev)
    return {"idx": len(_custom_events) - 1, **ev}


@router.delete("/custom/{idx}", status_code=200)
def delete_custom_event(
    idx: int,
    current_user: User = Depends(get_current_user),
):
    """Șterge o știre personalizată după index."""
    if idx < 0 or idx >= len(_custom_events):
        raise HTTPException(status_code=404, detail="Index invalid")
    removed = _custom_events.pop(idx)
    return {"deleted": removed["title"]}
