# Paylo

Paylo is a financial wellbeing application that treats overspending as a behavioural
problem rather than an accounting one. Instead of only showing where money went, it
correlates spending with the user's mood, detects the emotional triggers behind
impulse purchases, and gives personalised coaching through a conversational AI.

Built as a full-stack project: a FastAPI backend with a scikit-learn ML layer and
Google Gemini integration, and a React single-page frontend.

## What it does

**Mood-aware transaction tracking.** Every transaction can be logged together with the
mood that accompanied it. Over time this builds a dataset linking emotional state to
spending behaviour, which drives the rest of the application.

**Purchase follow-ups.** Days after a purchase, Paylo asks how the user feels about it
now. Comparing mood at purchase time against mood later separates purchases that
brought lasting satisfaction from those that were momentary impulses.

**Spending trigger detection.** The analyzer looks for patterns — time of day, day of
week, mood state, category — that reliably precede unplanned spending, and surfaces
them as concrete triggers.

**AI coach.** A chat interface backed by Google Gemini. The prompt is assembled from
the user's real data: recent transactions, budget status, detected triggers, streak
state, and relevant world events, so the advice is grounded rather than generic.

**FOMO profiling.** A quiz assigns the user a fear-of-missing-out profile and score,
which is then used to calibrate how aggressively the app intervenes on discretionary
purchases.

**Budget management.** Per-category budgets with limits, change history, and recurring
payment handling.

**Financial simulation.** Projects future balance under user-defined "what if"
scenarios, combining a regression forecast with the scenario's assumptions.

**Wellbeing score and streaks.** A composite score built from budget adherence,
savings progress, habit streak, and average mood, tracked over time.

**Contextual world events.** Economic and market events are matched against the user's
own spending profile, so only the ones relevant to their categories are shown.

## Machine learning

The ML layer lives in `backend/app/ml/` and uses scikit-learn:

| Model | Purpose |
|---|---|
| TF-IDF + Multinomial Naive Bayes | Categorise transactions from their free-text description, with a confidence score |
| K-Means (5 clusters) | Assign a spending personality profile from behavioural features |
| IsolationForest | Flag anomalous transactions, with a generated explanation of why |
| LinearRegression | Forecast monthly spending several months ahead |

A keyword-matching categoriser acts as the fallback and as the source of labelled
training data in `backend/app/ml/training_data.py`.

## Tech stack

**Backend** — Python, FastAPI, SQLAlchemy, Pydantic, SQLite, scikit-learn, pandas,
NumPy, JWT authentication via python-jose, bcrypt password hashing through passlib,
Google Gemini via `google-genai`.

**Frontend** — React 19, Vite, React Router, Tailwind CSS, Recharts, Axios,
lucide-react.

## Project structure

```
.
├── backend/
│   ├── app/
│   │   ├── ml/              # scikit-learn models and the spending analyzer
│   │   ├── models/          # SQLAlchemy ORM models
│   │   ├── routers/         # API endpoints, one module per domain
│   │   ├── services/        # Authentication and password hashing
│   │   ├── config.py        # Settings loaded from the environment
│   │   └── database.py      # Engine and session management
│   ├── main.py              # FastAPI application and router registration
│   ├── seed.py              # Demo data generator
│   ├── requirements.txt
│   └── .env.example
└── frontend/
    ├── src/
    │   ├── pages/           # Home, Transactions, Budget, Coach, Simulate, Fomo, Login, Register
    │   ├── components/      # Shared layout
    │   ├── context/         # Authentication context
    │   ├── services/        # Axios client with token interceptors
    │   └── assets/
    ├── index.html
    ├── vite.config.js
    └── package.json
```

## Getting started

### Requirements

- Python 3.10 or newer (verified on 3.12)
- Node.js 18 or newer
- A Google Gemini API key ([aistudio.google.com](https://aistudio.google.com/app/apikey))

### Backend

```bash
cd backend
python3 -m venv venv
source venv/bin/activate          # Windows: venv\Scripts\activate
pip install -r requirements.txt

cp .env.example .env               # then edit .env and add your Gemini API key
python seed.py                     # optional: load demo accounts
uvicorn main:app --reload
```

The API runs on `http://localhost:8000`. Interactive documentation is available at
`http://localhost:8000/docs`.

### Frontend

```bash
cd frontend
npm install
npm run dev
```

The application runs on `http://localhost:5173`. Vite proxies `/api` to the backend,
so no additional configuration is needed for local development.

### Environment variables

| Variable | Required | Description |
|---|---|---|
| `DATABASE_URL` | yes | SQLAlchemy connection string, e.g. `sqlite:///./paylo.db` |
| `SECRET_KEY` | yes | Key used to sign JWT tokens |
| `GEMINI_API_KEY` | yes | Google Gemini API key for the AI coach |
| `ALGORITHM` | no | JWT signing algorithm, defaults to `HS256` |
| `ACCESS_TOKEN_EXPIRE_MINUTES` | no | Token lifetime, defaults to one week |
| `NEWS_API_KEY` | no | Enables live world events; falls back to a built-in set when unset |

### Demo accounts

`python seed.py` creates four accounts, each with several months of generated
transactions, mood logs, budgets, and streaks. All use the password `demo123`:

| Account | Profile |
|---|---|
| `demo@paylo.ro` | Mixed spending behaviour |
| `demo_good@paylo.ro` | Disciplined saver |
| `demo_bad@paylo.ro` | Impulsive spender |
| `demo_neutral@paylo.ro` | Average spender |

## API

All endpoints are prefixed with `/api`. Everything except registration, login, and the
health check requires a `Bearer` token.

| Area | Endpoints |
|---|---|
| Auth | `POST /auth/register`, `POST /auth/token`, `POST /auth/demo`, `GET /auth/me`, `PUT /auth/me/budget`, `PUT /auth/me/onboarding` |
| Transactions | `GET /transactions/`, `POST /transactions/`, `GET /transactions/summary`, `GET /transactions/pending`, `POST /transactions/{id}/confirm` |
| Budget | `GET /budget/`, `POST /budget/`, `GET /budget/history` |
| Wellbeing | `GET /wellbeing/score`, `GET /wellbeing/history`, `GET /wellbeing/triggers`, `POST /wellbeing/mood` |
| Mood follow-up | `GET /mood-followup/pending`, `GET /mood-followup/insights`, `POST /mood-followup/log`, `POST /mood-followup/{id}/followup` |
| AI coach | `POST /coach/` |
| ML insights | `GET /ml/categorize`, `GET /ml/personality`, `GET /ml/anomalies`, `GET /ml/forecast` |
| FOMO | `GET /fomo/questions`, `POST /fomo/quiz`, `GET /fomo/profile` |
| Simulation | `POST /simulate/` |
| Recurring | `GET /recurring/`, `POST /recurring/`, `POST /recurring/process`, `PATCH /recurring/{id}/toggle`, `DELETE /recurring/{id}` |
| World events | `GET /world-events/`, `GET /world-events/insights`, `GET /world-events/custom`, `POST /world-events/custom`, `DELETE /world-events/custom/{idx}` |
| Health | `GET /health` |

## Development

```bash
cd frontend
npm run lint       # ESLint
npm run build      # Production build
```

## Notes

The user interface is in Romanian, and the AI coach responds in Romanian. The codebase,
API, and documentation are in English.

The database schema is created automatically on startup via
`Base.metadata.create_all`, so no migration step is required to run the project
locally.
