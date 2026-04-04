from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
import asyncio

from app.database import engine, Base
from app.routers import auth, transactions, budget, wellbeing, coach, habits, simulate, ml_insights, fomo, mood_followup, world_events, recurring
from app.routers.world_events import background_refresh_loop

Base.metadata.create_all(bind=engine)


@asynccontextmanager
async def lifespan(app: FastAPI):
    task = asyncio.create_task(background_refresh_loop())
    yield
    task.cancel()
    try:
        await task
    except asyncio.CancelledError:
        pass


app = FastAPI(title="Paylo API", version="1.0.0", description="Paylo the AI coach for financial wellbeing", lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(auth.router, prefix="/api/auth", tags=["auth"])
app.include_router(transactions.router, prefix="/api/transactions", tags=["transactions"])
app.include_router(budget.router, prefix="/api/budget", tags=["budget"])
app.include_router(wellbeing.router, prefix="/api/wellbeing", tags=["wellbeing"])
app.include_router(coach.router, prefix="/api/coach", tags=["coach"])
app.include_router(habits.router, prefix="/api/habits", tags=["habits"])
app.include_router(simulate.router, prefix="/api/simulate", tags=["simulate"])
app.include_router(ml_insights.router, prefix="/api/ml", tags=["ml"])
app.include_router(fomo.router, prefix="/api/fomo", tags=["fomo"])
app.include_router(mood_followup.router, prefix="/api/mood-followup", tags=["mood-followup"])
app.include_router(world_events.router, prefix="/api/world-events", tags=["world-events"])
app.include_router(recurring.router, prefix="/api/recurring", tags=["recurring"])


@app.get("/api/health")
def health():
    return {"status": "ok"}
