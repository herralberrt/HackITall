from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import List

from app.database import get_db
from app.models.models import User
from app.services.auth_service import get_current_user

router = APIRouter()

QUESTIONS = [
    {
        "id": 1,
        "text": "Cumperi ceva pentru că prietenii tăi îl au sau îl vor?",
        "options": [
            {"value": 0, "label": "Niciodată"},
            {"value": 1, "label": "Rar"},
            {"value": 2, "label": "Uneori"},
        ],
    },
    {
        "id": 2,
        "text": "Te simți anxios sau grăbit când vezi oferte limitate ('Stoc limitat!', 'Expiră în 2h')?",
        "options": [
            {"value": 0, "label": "Deloc"},
            {"value": 1, "label": "Puțin"},
            {"value": 2, "label": "Mereu"},
        ],
    },
    {
        "id": 3,
        "text": "Cumperi lucruri la reducere chiar dacă nu aveai nevoie de ele?",
        "options": [
            {"value": 0, "label": "Nu"},
            {"value": 1, "label": "Câteodată"},
            {"value": 2, "label": "Des"},
        ],
    },
    {
        "id": 4,
        "text": "Urmărești influenceri/creatori și cumperi produse pe care le recomandă?",
        "options": [
            {"value": 0, "label": "Nu urmăresc sau nu cumpăr"},
            {"value": 1, "label": "Rar"},
            {"value": 2, "label": "Frecvent"},
        ],
    },
    {
        "id": 5,
        "text": "Te afectează regretul că nu ai cumpărat ceva (și apoi îl cumperi mai scump)?",
        "options": [
            {"value": 0, "label": "Nu"},
            {"value": 1, "label": "Câteodată"},
            {"value": 2, "label": "Da, des"},
        ],
    },
]

FOMO_PROFILES = {
    "rational": {
        "label": "Cumpărător Rațional",
        "emoji": "🟢",
        "score_range": "0–3",
        "description": "Deciziile tale financiare sunt independente și bine gândite. Rareori ești influențat de presiunea socială sau ofertele artificiale.",
        "tip": "Continuă să evaluezi achizițiile după valoarea reală, nu după popularitate.",
    },
    "moderate": {
        "label": "FOMO Moderat",
        "emoji": "🟡",
        "score_range": "4–6",
        "description": "Uneori presiunea socială sau ofertele limitate îți influențează deciziile. Ești conștient de asta, dar nu reziști întotdeauna.",
        "tip": "Înainte de o achiziție impulsivă, întreabă-te: 'Aș cumpăra asta dacă nimeni nu ar ști?' ",
    },
    "intense": {
        "label": "FOMO Intens",
        "emoji": "🔴",
        "score_range": "7–10",
        "description": "Deciziile tale sunt puternic influențate de presiunea socială și frica de a rata ceva. Asta poate genera cheltuieli regretate.",
        "tip": "Încearcă regula de 48h: dacă după 48h încă îți dorești acel lucru fără presiune externă, atunci e o dorință reală.",
    },
}


def _get_fomo_type(score: int) -> str:
    if score <= 3:
        return "rational"
    elif score <= 6:
        return "moderate"
    return "intense"


class QuizAnswer(BaseModel):
    question_id: int
    value: int  # 0, 1, or 2


class QuizSubmit(BaseModel):
    answers: List[QuizAnswer]


@router.get("/questions")
def get_questions():
    """Returnează întrebările quiz-ului FOMO."""
    return {"questions": QUESTIONS}


@router.post("/quiz")
def submit_quiz(
    payload: QuizSubmit,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """Procesează răspunsurile, calculează scorul FOMO și salvează profilul."""
    if len(payload.answers) != len(QUESTIONS):
        raise HTTPException(status_code=400, detail=f"Trebuie {len(QUESTIONS)} răspunsuri.")

    valid_ids = {q["id"] for q in QUESTIONS}
    for ans in payload.answers:
        if ans.question_id not in valid_ids:
            raise HTTPException(status_code=400, detail=f"ID întrebare invalid: {ans.question_id}")
        if ans.value not in (0, 1, 2):
            raise HTTPException(status_code=400, detail="Valorile acceptate sunt 0, 1 sau 2.")

    total = sum(ans.value for ans in payload.answers)
    # Normalizare la 0-10 (max posibil = 10)
    fomo_score = round((total / (len(QUESTIONS) * 2)) * 10)
    fomo_type = _get_fomo_type(fomo_score)

    current_user.fomo_score = fomo_score
    current_user.fomo_type = fomo_type
    db.commit()

    profile = FOMO_PROFILES[fomo_type]
    return {
        "fomo_score": fomo_score,
        "fomo_type": fomo_type,
        **profile,
    }


@router.get("/profile")
def get_fomo_profile(
    current_user: User = Depends(get_current_user),
):
    """Returnează profilul FOMO salvat al userului."""
    if current_user.fomo_score is None:
        return {"completed": False, "message": "Quiz-ul FOMO nu a fost completat încă."}

    profile = FOMO_PROFILES.get(current_user.fomo_type, FOMO_PROFILES["rational"])
    return {
        "completed": True,
        "fomo_score": current_user.fomo_score,
        "fomo_type": current_user.fomo_type,
        **profile,
    }
