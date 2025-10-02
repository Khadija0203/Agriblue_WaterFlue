# Health Check Routes
# AgriBlue WaterFlue API Gateway

from fastapi import APIRouter, status
from typing import Dict
import httpx
import logging

from app.config import settings

logger = logging.getLogger(__name__)

router = APIRouter()


@router.get(
    "/health",
    status_code=status.HTTP_200_OK,
    summary="Health check",
    description="Check if API Gateway is running"
)
async def health_check() -> Dict:
    """Simple health check endpoint"""
    return {
        "status": "healthy",
        "service": settings.app_name,
        "version": settings.app_version
    }


@router.get(
    "/health/detailed",
    status_code=status.HTTP_200_OK,
    summary="Detailed health check",
    description="Check health of API Gateway and all dependent microservices"
)
async def detailed_health_check() -> Dict:
    """
    Detailed health check that verifies connectivity to all microservices:
    - Data Collector
    - Predictive AI
    - Gen AI Assistant
    - PostgreSQL
    """
    health_status = {
        "api_gateway": "healthy",
        "services": {}
    }
    
    async with httpx.AsyncClient(timeout=5.0) as client:
        # Check Data Collector
        try:
            response = await client.get(f"{settings.data_collector_url}/health")
            health_status["services"]["data_collector"] = {
                "status": "healthy" if response.status_code == 200 else "unhealthy",
                "url": settings.data_collector_url
            }
        except Exception as e:
            health_status["services"]["data_collector"] = {
                "status": "unreachable",
                "error": str(e),
                "url": settings.data_collector_url
            }
        
        # Check Predictive AI (will be implemented later)
        health_status["services"]["predictive_ai"] = {
            "status": "not_implemented",
            "url": settings.predictive_ai_url
        }
        
        # Check Gen AI Assistant (will be implemented later)
        health_status["services"]["gen_ai"] = {
            "status": "not_implemented",
            "url": settings.gen_ai_url
        }
    
    # Check PostgreSQL connection
    try:
        from sqlalchemy import text
        from app.services.data_service import AsyncSessionLocal
        
        async with AsyncSessionLocal() as session:
            await session.execute(text("SELECT 1"))
            health_status["services"]["database"] = {
                "status": "healthy",
                "host": settings.postgres_host,
                "database": settings.postgres_db
            }
    except Exception as e:
        health_status["services"]["database"] = {
            "status": "unhealthy",
            "error": str(e),
            "host": settings.postgres_host
        }
    
    # Determine overall status
    all_healthy = all(
        service.get("status") in ["healthy", "not_implemented"] 
        for service in health_status["services"].values()
    )
    health_status["overall_status"] = "healthy" if all_healthy else "degraded"
    
    return health_status
