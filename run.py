#!/usr/bin/env python3
"""
Startup script for Shopify Insights Application
"""
import uvicorn
from app.config import settings

if __name__ == "__main__":
    print("Starting Shopify Insights Application...")
    print(f"App: {settings.app_name}")
    print(f"Debug: {settings.debug}")
    print(f"Log Level: {settings.log_level}")
    print("Starting server at http://localhost:8000")
    print("API Documentation: http://localhost:8000/docs")
    print("Press Ctrl+C to stop")
    
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=settings.debug,
        log_level=settings.log_level.lower()
    )
