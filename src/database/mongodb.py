from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from typing import Optional, List
from datetime import datetime, timedelta
import logging
from ..config.settings import settings
from ..models.news import NewsArticleDB, NewsCategory

logger = logging.getLogger(__name__)

class MongoDB:
    client: Optional[AsyncIOMotorClient] = None
    db: Optional[AsyncIOMotorDatabase] = None
    
    async def connect(self):
        """Connect to MongoDB"""
        try:
            self.client = AsyncIOMotorClient(settings.mongodb_url)
            self.db = self.client[settings.mongodb_db_name]
            
            # Ensure indexes exist (idempotent - no-op if already exists)
            # These are created once and cached by MongoDB
            await self.db.news.create_index([("url", 1)], unique=True, background=True)
            await self.db.news.create_index([("category", 1), ("sent", 1)], background=True)
            await self.db.news.create_index([("published_at", -1)], background=True)
            
            logger.info("Connected to MongoDB successfully")
        except Exception as e:
            logger.error(f"Failed to connect to MongoDB: {e}")
            raise
    
    async def disconnect(self):
        """Disconnect from MongoDB"""
        if self.client:
            self.client.close()
            logger.info("Disconnected from MongoDB")
    
    async def save_article(self, article: NewsArticleDB) -> bool:
        """Save a news article to database"""
        try:
            article_dict = article.model_dump(by_alias=True, exclude={"id"})
            await self.db.news.insert_one(article_dict)
            return True
        except Exception as e:
            if "duplicate key error" in str(e):
                logger.debug(f"Article already exists: {article.url}")
                return False
            logger.error(f"Error saving article: {e}")
            return False
    
    async def get_unsent_articles(
        self, 
        category: Optional[NewsCategory] = None, 
        limit: int = 5
    ) -> List[NewsArticleDB]:
        """Get unsent articles by category"""
        try:
            query = {"sent": False}
            if category:
                query["category"] = category.value
            
            cursor = self.db.news.find(query).sort("published_at", -1).limit(limit)
            articles = await cursor.to_list(length=limit)
            
            return [NewsArticleDB(**article) for article in articles]
        except Exception as e:
            logger.error(f"Error fetching unsent articles: {e}")
            return []
    
    async def mark_as_sent(self, article_urls: List[str]) -> int:
        """Mark articles as sent"""
        try:
            result = await self.db.news.update_many(
                {"url": {"$in": article_urls}},
                {
                    "$set": {
                        "sent": True,
                        "sent_at": datetime.utcnow()
                    }
                }
            )
            return result.modified_count
        except Exception as e:
            logger.error(f"Error marking articles as sent: {e}")
            return 0
    
    async def cleanup_old_articles(self, days: int = 30) -> int:
        """Delete articles older than specified days"""
        try:
            cutoff_date = datetime.utcnow() - timedelta(days=days)
            result = await self.db.news.delete_many(
                {"created_at": {"$lt": cutoff_date}}
            )
            logger.info(f"Cleaned up {result.deleted_count} old articles")
            return result.deleted_count
        except Exception as e:
            logger.error(f"Error cleaning up old articles: {e}")
            return 0
    
    async def article_exists(self, url: str) -> bool:
        """Check if article exists in database"""
        try:
            count = await self.db.news.count_documents({"url": url})
            return count > 0
        except Exception as e:
            logger.error(f"Error checking article existence: {e}")
            return False

# Global instance
mongodb = MongoDB()