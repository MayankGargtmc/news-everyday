from pydantic import BaseModel, Field
from typing import Optional, List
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
    
    class Config:
        populate_by_name = True
        arbitrary_types_allowed = True