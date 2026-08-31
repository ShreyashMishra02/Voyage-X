from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from backend.routers.forecast import router as forecast_router
from backend.routers.auth import router as auth_router
from backend.routers.recommendation import router as recommendation_router
from backend.routers.vessels import router as vessels_router
from backend.routers.ports import router as ports_router
from backend.routers.cargo import router as cargo_router


app = FastAPI(title="VoyageX API", version="1.0.0")


# ============================================================
# CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ============================================================
# ROUTERS
# ============================================================

app.include_router(auth_router)

app.include_router(recommendation_router)
app.include_router(forecast_router)
app.include_router(vessels_router)

app.include_router(ports_router)

app.include_router(cargo_router)


# ============================================================
# ROOT
# ============================================================


@app.get("/")
async def root():

    return {"message": "VoyageX API is running"}


@app.get("/health")
async def health():

    return {"status": "healthy"}