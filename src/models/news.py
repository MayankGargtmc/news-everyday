from pydantic import BaseModel, Field, field_validator
from typing import Optional, List, Any
from datetime import datetime
from enum import Enum

class NewsCategory(str, Enum):
    STARTUPS = "startups"
    AI = "ai"
    POLITICS = "politics"
    SPORTS = "sports"
    TECHNOLOGY = "technology"
    OTHER = "other"

class NewsSource(str, Enum):
    NEWSAPI = "newsapi"
    GUARDIAN = "guardian"
    RSS = "rss"
    SCRAPER = "scraper"

class NewsArticle(BaseModel):
    title: str
    description: Optional[str] = None
    url: str
    source: str
    category: NewsCategory
    published_at: datetime
    fetched_from: NewsSource
    summarized: bool = False
    
    class Config:
        use_enum_values = True

class NewsArticleDB(NewsArticle):
    id: Optional[str] = Field(None, alias="_id")
    sent: bool = False
    sent_at: Optional[datetime] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    
    @field_validator('id', mode='before')
    @classmethod
    def convert_objectid(cls, v: Any) -> Optional[str]:
        """Convert MongoDB ObjectId to string"""
        if v is None:
            return None
        return str(v)
    
    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True