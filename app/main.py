import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from sqlalchemy.orm import Session
from datetime import datetime

from app.config import settings
from app.database.connection import get_db, init_database, test_database_connection
from app.models.schemas import (
    FetchInsightsRequest, InsightsResponse, CompetitorAnalysisRequest,
    CompetitorResponse, ErrorResponse
)
from app.services.insights_service import insights_service
from app.services.competitor_service import competitor_service
from app.services.scraper_service import scraper_service

logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("Starting Shopify Insights application...")
    try:
        if test_database_connection():
            init_database()
            logger.info("Database initialized successfully")
        else:
            logger.warning("Database connection failed - running in demo mode")
    except Exception as e:
        logger.error(f"Failed to initialize database: {e}")
        logger.info("Application will run without database functionality")

    yield

    logger.info("Shutting down Shopify Insights application...")
    scraper_service.cleanup()
    logger.info("Scraper service cleaned up")


app = FastAPI(
    title=settings.app_name,
    description="A comprehensive tool for extracting insights from Shopify stores, designed for GenAI Developer Interns.",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
    lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/")
async def root():
    return {
        "message": "Shopify Store Insights Fetcher API",
        "version": "1.0.0",
        "status": "running",
        "docs": "/docs",
        "note": "Database functionality may be limited if MySQL is not configured"
    }


@app.get("/health")
async def health_check():
    try:
        db_status = "connected" if test_database_connection() else "disconnected"
        return {
            "status": "healthy",
            "database": db_status,
            "timestamp": datetime.utcnow().isoformat() + "Z"
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        return {
            "status": "healthy",
            "database": "unavailable",
            "error": str(e),
            "timestamp": "2024-01-15T10:30:00Z"
        }


@app.post("/api/v1/insights/fetch", response_model=InsightsResponse)
async def fetch_store_insights(request: FetchInsightsRequest):
    logger.info(f"Received request to fetch insights for: {request.website_url}")
    try:
        try:
            db = get_db()
            insights_data = await insights_service.fetch_store_insights(
                str(request.website_url), db
            )
        except Exception as db_error:
            logger.warning(f"Database not available, running in demo mode: {db_error}")
            insights_data = await scraper_service.scrape_store_insights(
                str(request.website_url)
            )

        return InsightsResponse(
            success=True,
            message="Insights fetched successfully",
            data=insights_data
        )
    except ValueError as e:
        logger.warning(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                success=False,
                message="Invalid input",
                error_code="VALIDATION_ERROR",
                details=str(e)
            ).model_dump()
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to fetch store insights: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorResponse(
                success=False,
                message="An unexpected error occurred",
                error_code="INTERNAL_ERROR",
                details=str(e)
            ).model_dump()
        )


@app.get("/api/v1/insights/{store_id}", response_model=InsightsResponse)
async def get_stored_insights(store_id: int):
    logger.info(f"Retrieving stored insights for store ID: {store_id}")

    if not test_database_connection():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database not available - insights not persisted"
        )

    db = get_db()
    insights = insights_service.get_store_insights(store_id, db)

    if not insights:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                success=False,
                message="Store insights not found",
                error_code="NOT_FOUND"
            ).model_dump()
        )
    return InsightsResponse(
        success=True,
        message="Insights retrieved successfully",
        data=insights
    )


@app.post("/api/v1/competitors/analyze", response_model=CompetitorResponse)
async def analyze_competitors(request: CompetitorAnalysisRequest):
    logger.info(f"Received request to analyze competitors for: {request.website_url}")
    try:
        try:
            db = get_db()
            competitor_analysis = await competitor_service.analyze_competitors(
                str(request.website_url),
                request.max_competitors,
                db
            )
        except Exception as db_error:
            logger.warning(f"Database not available, running competitor analysis without persistence: {db_error}")
            competitor_analysis = await competitor_service.analyze_competitors(
                str(request.website_url),
                request.max_competitors,
                None
            )

        return CompetitorResponse(
            success=True,
            message="Competitor analysis completed successfully",
            data=competitor_analysis
        )
    except ValueError as e:
        logger.warning(f"Validation error: {e}")
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=ErrorResponse(
                success=False,
                message="Invalid input",
                error_code="VALIDATION_ERROR",
                details=str(e)
            ).model_dump()
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to analyze competitors: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorResponse(
                success=False,
                message="An unexpected error occurred during competitor analysis",
                error_code="INTERNAL_ERROR",
                details=str(e)
            ).model_dump()
        )


@app.get("/api/v1/competitors/{store_id}", response_model=CompetitorResponse)
async def get_competitor_analysis(store_id: int):
    logger.info(f"Retrieving competitor analysis for store ID: {store_id}")

    if not test_database_connection():
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Database not available - competitor analysis not persisted"
        )

    db = get_db()
    competitor_analysis = competitor_service.get_competitor_analysis(store_id, db)

    if not competitor_analysis:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=ErrorResponse(
                success=False,
                message="Competitor analysis not found",
                error_code="NOT_FOUND"
            ).model_dump()
        )
    return CompetitorResponse(
        success=True,
        message="Competitor analysis retrieved successfully",
        data=competitor_analysis
    )


@app.get("/api/v1/stores")
async def list_stores():
    try:
        if not test_database_connection():
            raise HTTPException(
                status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                detail="Database not available - no stores to list"
            )

        from app.models.database import Store

        db = get_db()
        stores = db.query(Store).all()

        return {
            "success": True,
            "message": "Stores listed successfully",
            "data": [
                {"id": store.id, "domain": store.domain, "brand_name": store.brand_name}
                for store in stores
            ]
        }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Failed to list stores: {e}")
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=ErrorResponse(
                success=False,
                message="An unexpected error occurred while listing stores",
                error_code="INTERNAL_ERROR",
                details=str(e)
            ).model_dump()
        )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=settings.debug, log_level=settings.log_level.lower())
