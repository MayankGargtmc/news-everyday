from pydantic_settings import BaseSettings
from typing import Optional, List
import os
from pathlib import Path

class Settings(BaseSettings):
    # MongoDB
    mongodb_url: str = "mongodb://localhost:27017"
    mongodb_db_name: str = "whatsapp_news_bot"
    
    # News APIs
    newsapi_key: Optional[str] = None
    guardian_api_key: Optional[str] = None
    
    # AI Summarization (Gemini is free-tier friendly)
    gemini_api_key: Optional[str] = None
    anthropic_api_key: Optional[str] = None
    openai_api_key: Optional[str] = None
    
    # WhatsApp
    whatsapp_session_path: str = "./whatsapp_session"
    whatsapp_group_id: Optional[str] = None
    
    # Scheduler
    send_time: str = "08:00"
    timezone: str = "Asia/Kolkata"
    
    # News Configuration
    news_per_category: int = 5
    categories: str = "startups,ai,politics,sports,technology"
    
    class Config:
        env_file = ".env"
        case_sensitive = False
    
    @property
    def category_list(self) -> List[str]:
        return [cat.strip() for cat in self.categories.split(",")]
    
    @property
    def has_ai_summarization(self) -> bool:
        return bool(self.anthropic_api_key or self.openai_api_key or self.gemini_api_key)

settings = Settings()