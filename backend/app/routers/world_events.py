from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from typing import Optional
import httpx
from datetime import datetime, timedelta

from app.database import get_db
from app.models.models import User, Transaction, CategoryType
from app.services.auth_service import get_current_user
from app.config import settings

router = APIRouter()

# Cache simplu în memorie — re-fetch la fiecare 30 minute
_cache: dict = {"data": None, "fetched_at": None}
CACHE_MINUTES = 30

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
        "financial_tip": "Reducerile mari activează FOMO. Înainte să cumperi, întreabă-te: 'Aș cumpăra asta la preț normal?' Dacă nu → skip.",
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


def _get_personalized_tips(events: list, user: User, spending_categories: list) -> list:
    """Generează sfaturi personalizate pe baza știrilor + profilul userului."""
    tips = []
    for ev in events:
        tip = {"event_title": ev["title"], "impact": ev["impact"], "tip": ev["financial_tip"]}

        # Personalizare după cheltuielile userului
        if ev["category"] == "energie" and "utilities" in spending_categories:
            tip["tip"] += f" Tu cheltuiești deja pe utilități — mărește limita de buget pentru această categorie."
        if ev["category"] == "retail" and user.fomo_type == "intense":
            tip["tip"] = "⚠️ FOMO Alert: " + tip["tip"]
        if ev["category"] == "inflatie" and user.main_goal and "urgenta" in user.main_goal.lower():
            tip["tip"] += " Fondul de urgență devine și mai important în perioadele cu inflație ridicată."

        tips.append(tip)
    return tips


@router.get("/")
async def get_world_events(
    current_user: User = Depends(get_current_user),
):
    """Returnează știrile financiare curente (local România + global live)."""
    global _cache
    now = datetime.utcnow()

    # Verifică cache
    if (
        _cache["data"] is not None
        and _cache["fetched_at"] is not None
        and (now - _cache["fetched_at"]) < timedelta(minutes=CACHE_MINUTES)
    ):
        events = _cache["data"]
    else:
        live = await _fetch_from_newsapi()
        # Combină: știri locale hardcodate (România) + știri globale live
        events = FALLBACK_EVENTS + live
        _cache = {"data": events, "fetched_at": now}

    return {
        "events": [
            {
                **ev,
                "impact_icon": IMPACT_ICONS.get(ev.get("impact", "neutral"), "📊"),
                "category_label": CATEGORY_LABELS.get(ev.get("category", ""), ev.get("category", "Global")),
            }
            for ev in events
        ],
        "source": "live+local" if settings.NEWS_API_KEY else "local",
        "updated_at": now.isoformat(),
    }


@router.get("/insights")
async def get_personalized_insights(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Sfaturi personalizate pe baza știrilor + profilul și cheltuielile userului."""
    global _cache
    now = datetime.utcnow()

    if (
        _cache["data"] is not None
        and _cache["fetched_at"] is not None
        and (now - _cache["fetched_at"]) < timedelta(minutes=CACHE_MINUTES)
    ):
        events = _cache["data"]
    else:
        live = await _fetch_from_newsapi()
        events = FALLBACK_EVENTS + live
        _cache = {"data": events, "fetched_at": now}

    # Categoriile pe care userul cheltuiește efectiv
    user_txs = db.query(Transaction).filter(
        Transaction.user_id == current_user.id,
        Transaction.is_pending == False,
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
        "fomo_alert": current_user.fomo_type == "intense" and any(
            ev.get("category") == "retail" for ev in events
        ),
    }
