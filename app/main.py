
from contextlib import asynccontextmanager

import httpx

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

from app.config import settings
from app.database import Base, engine
from app import models

from app.api.eval import router as eval_router
from app.api.auth import router as auth_router
from app.api.restaurants import router as restaurants_router
from app.api.menus import router as menus_router
from app.api.cart import router as cart_router
from app.api.orders import router as orders_router
from app.api.ai import router as ai_router

from app.mcp_server import mcp


# --------------------------------------------------
# Database Initialization
# --------------------------------------------------

Base.metadata.create_all(bind=engine)


# --------------------------------------------------
# MCP Application
# --------------------------------------------------

mcp_app = mcp.streamable_http_app()


# --------------------------------------------------
# Application Lifespan
# --------------------------------------------------

@asynccontextmanager
async def lifespan(app: FastAPI):

    # Start MCP session manager
    async with mcp.session_manager.run():
        yield


# --------------------------------------------------
# FastAPI Application
# --------------------------------------------------

app = FastAPI(
    title=settings.app_name,
    version="0.1.0",
    lifespan=lifespan
)


# --------------------------------------------------
# CORS Configuration
# --------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        *([settings.frontend_origin] if settings.frontend_origin else [])
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)


# --------------------------------------------------
# API Routes
# --------------------------------------------------

app.include_router(eval_router)
app.include_router(auth_router)
app.include_router(restaurants_router)
app.include_router(menus_router)
app.include_router(cart_router)
app.include_router(orders_router)
app.include_router(ai_router)




# --------------------------------------------------
# Address Geocoding Proxy
# --------------------------------------------------

@app.get("/api/geocode", tags=["Geocoding"])
async def geocode_address(
    q: str = Query(..., min_length=3, max_length=200)
):
    try:
        async with httpx.AsyncClient(timeout=10.0) as client:
            response = await client.get(
                "https://photon.komoot.io/api/",
                params={
                    "q": q.strip(),
                    "limit": 10,
                    "lang": "en",
                    "countrycode": "in"
                },
                headers={
                    "User-Agent": "TwiggyGenie/1.0"
                }
            )
            response.raise_for_status()
            return response.json()

    except httpx.TimeoutException:
        raise HTTPException(
            status_code=504,
            detail="Address search timed out."
        )
    except httpx.HTTPError:
        raise HTTPException(
            status_code=502,
            detail="Address search service is temporarily unavailable."
        )

# --------------------------------------------------
# Health Check
# --------------------------------------------------

@app.get("/health", tags=["health"])
def health():
    return {"status": "ok"}


# --------------------------------------------------
# Mount MCP Server
# --------------------------------------------------

app.mount("/", mcp_app)
