import os
from typing import Optional
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    database_url: str = "mysql://username:password@localhost:3306/shopify_insights"
    db_host: str = "localhost"
    db_port: int = 3306
    db_name: str = "shopify_insights"
    db_user: str = "username"
    db_password: str = "password"
    
    openai_api_key: Optional[str] = None
    
    app_name: str = "Shopify Insights Fetcher"
    debug: bool = True
    log_level: str = "INFO"
    
    scraping_delay: int = 2
    max_retries: int = 3
    request_timeout: int = 30
    user_agent_rotation: bool = True
    
    chrome_driver_path: Optional[str] = None
    headless_browser: bool = True
    browser_timeout: int = 30
    
    class Config:
        env_file = ".env"
        case_sensitive = False


settings = Settings()
