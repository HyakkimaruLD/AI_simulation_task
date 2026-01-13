from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from contextlib import asynccontextmanager
from app.core.config import settings
from app.core.redis_client import RedisClient
from app.api.internal import credits as internal_credits
from app.api.public import subscription as public_subscription
from app.api.public import transactions as public_transactions
from app.api.admin import subscription_plans as admin_plans


@asynccontextmanager
async def lifespan(app: FastAPI):
    """Lifecycle events"""
    await RedisClient.get_client()
    yield
    await RedisClient.close()


app = FastAPI(
    title=settings.APP_NAME,
    debug=settings.DEBUG,
    lifespan=lifespan
)

# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(internal_credits.router)
app.include_router(public_subscription.router)
app.include_router(public_transactions.router)
app.include_router(admin_plans.router)


@app.get("/")
async def root():
    return {
        "message": "Subscription & Credits System API",
        "version": "1.0.0",
        "docs": "/docs"
    }


@app.get("/health")
async def health():
    return {"status": "ok"}
