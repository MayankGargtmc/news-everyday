from fastapi import FastAPI, BackgroundTasks
from contextlib import asynccontextmanager
import logging
from typing import Dict, List

from .config.settings import settings
from .database.mongodb import mongodb
from .models.news import NewsArticle, NewsArticleDB, NewsCategory
from .services.news_fetcher import NewsFetcher
from .services.categorizer import Categorizer
from .services.summarizer import Summarizer
from .services.whatsapp_sender import WhatsAppSender
from .utils.scheduler import NewsScheduler

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

# Global instances
news_fetcher = NewsFetcher()
categorizer = Categorizer()
summarizer = Summarizer()
whatsapp_sender = WhatsAppSender()
scheduler = NewsScheduler()

@asynccontextmanager
async def lifespan(app: FastAPI):
    """Startup and shutdown events"""
    # Startup
    logger.info("Starting WhatsApp News Bot...")
    await mongodb.connect()
    await whatsapp_sender.initialize()
    
    # Schedule daily news
    scheduler.schedule_daily_news(process_and_send_news)
    scheduler.start()
    
    logger.info(f"Next news delivery: {scheduler.get_next_run_time()}")
    logger.info("Bot is ready!")
    
    yield
    
    # Shutdown
    logger.info("Shutting down...")
    scheduler.shutdown()
    await whatsapp_sender.disconnect()
    await mongodb.disconnect()

app = FastAPI(
    title="WhatsApp News Bot",
    description="Daily news aggregation and delivery bot for WhatsApp",
    version="1.0.0",
    lifespan=lifespan
)

async def process_and_send_news():
    """Main job: Fetch, process, and send daily news"""
    logger.info("Starting daily news processing...")
    
    all_articles_by_category: Dict[NewsCategory, List[NewsArticle]] = {}
    
    try:
        # Process each category
        for category_str in settings.category_list:
            try:
                category = NewsCategory(category_str)
                logger.info(f"Processing category: {category.value}")
                
                # 1. Fetch news from all sources
                articles = await news_fetcher.fetch_all(category)
                logger.info(f"Fetched {len(articles)} articles for {category.value}")
                
                if not articles:
                    logger.warning(f"No articles found for {category.value}")
                    continue
                
                # 2. Filter duplicates and low-quality articles
                articles = categorizer.filter_duplicates(articles)
                articles = categorizer.filter_quality(articles)
                
                # 3. Verify and improve categorization
                for article in articles:
                    verified_category = categorizer.categorize(article)
                    article.category = verified_category
                
                # 4. Sort by relevance
                articles = categorizer.sort_by_relevance(articles, category)
                
                # 5. Summarize articles if AI is available
                if settings.has_ai_summarization:
                    for article in articles[:settings.news_per_category]:
                        try:
                            summary = await summarizer.summarize(
                                article.title, 
                                article.description
                            )
                            article.title = summary
                            article.summarized = True
                        except Exception as e:
                            logger.error(f"Failed to summarize article: {e}")
                            # Keep original title if summarization fails
                
                # 6. Save to database (avoiding duplicates)
                saved_count = 0
                for article in articles[:settings.news_per_category]:
                    article_db = NewsArticleDB(**article.model_dump())
                    if await mongodb.save_article(article_db):
                        saved_count += 1
                
                logger.info(f"Saved {saved_count} new articles for {category.value}")
                
                # 7. Get unsent articles for sending
                unsent = await mongodb.get_unsent_articles(
                    category=category,
                    limit=settings.news_per_category
                )
                
                logger.info(f"Found {len(unsent)} unsent articles for {category.value}")
                
                all_articles_by_category[category] = [
                    NewsArticle(**article.model_dump()) for article in unsent
                ]
                
            except Exception as e:
                logger.error(f"Error processing category {category_str}: {e}")
                continue
        
        # 8. Send all news via WhatsApp
        # Filter out empty categories
        articles_to_send = {
            cat: arts for cat, arts in all_articles_by_category.items() if arts
        }
        
        total_articles = sum(len(arts) for arts in articles_to_send.values())
        logger.info(f"Total articles to send: {total_articles} across {len(articles_to_send)} categories")
        
        if articles_to_send and total_articles > 0:
            await whatsapp_sender.send_daily_news(articles_to_send)
            
            # 9. Mark articles as sent
            all_urls = [
                article.url 
                for articles in articles_to_send.values() 
                for article in articles
            ]
            marked_count = await mongodb.mark_as_sent(all_urls)
            logger.info(f"Marked {marked_count} articles as sent")
        else:
            logger.warning("No articles to send - check if articles exist with sent=false")
        
        # 10. Cleanup old articles
        await mongodb.cleanup_old_articles(days=30)
        
        logger.info("Daily news processing completed successfully!")
        
    except Exception as e:
        logger.error(f"Error in news processing: {e}", exc_info=True)

@app.get("/")
async def root():
    """Health check endpoint"""
    return {
        "status": "running",
        "bot": "WhatsApp News Bot",
        "next_delivery": scheduler.get_next_run_time(),
        "ai_enabled": settings.has_ai_summarization
    }

@app.post("/trigger-now")
async def trigger_news_now(background_tasks: BackgroundTasks):
    """Manually trigger news processing (for testing)"""
    background_tasks.add_task(process_and_send_news)
    return {
        "message": "News processing triggered",
        "status": "running in background"
    }

@app.get("/status")
async def get_status():
    """Get bot status and statistics"""
    try:
        # Get some statistics from database
        total_articles = await mongodb.db.news.count_documents({})
        sent_articles = await mongodb.db.news.count_documents({"sent": True})
        
        return {
            "scheduler": {
                "running": scheduler.scheduler.running,
                "next_run": scheduler.get_next_run_time()
            },
            "database": {
                "total_articles": total_articles,
                "sent_articles": sent_articles,
                "pending_articles": total_articles - sent_articles
            },
            "configuration": {
                "categories": settings.category_list,
                "news_per_category": settings.news_per_category,
                "delivery_time": settings.send_time,
                "timezone": settings.timezone,
                "ai_enabled": settings.has_ai_summarization
            }
        }
    except Exception as e:
        logger.error(f"Error getting status: {e}")
        return {"error": str(e)}

@app.get("/articles/{category}")
async def get_articles(category: str, limit: int = 10):
    """Get recent articles by category"""
    try:
        cat = NewsCategory(category)
        articles = await mongodb.get_unsent_articles(category=cat, limit=limit)
        return {
            "category": category,
            "count": len(articles),
            "articles": [article.model_dump() for article in articles]
        }
    except ValueError:
        return {"error": f"Invalid category: {category}"}
    except Exception as e:
        logger.error(f"Error fetching articles: {e}")
        return {"error": str(e)}

@app.delete("/articles/cleanup")
async def cleanup_old_articles(days: int = 30):
    """Cleanup articles older than specified days"""
    try:
        deleted_count = await mongodb.cleanup_old_articles(days=days)
        return {
            "message": f"Cleaned up articles older than {days} days",
            "deleted_count": deleted_count
        }
    except Exception as e:
        logger.error(f"Error during cleanup: {e}")
        return {"error": str(e)}

@app.get("/debug/fetch/{category}")
async def debug_fetch_category(category: str):
    """Debug endpoint: Fetch and show raw articles for a category (without saving)"""
    try:
        cat = NewsCategory(category)
        logger.info(f"[DEBUG] Fetching articles for {category}")
        
        # Fetch raw articles
        articles = await news_fetcher.fetch_all(cat)
        
        return {
            "category": category,
            "total_fetched": len(articles),
            "ai_enabled": settings.has_ai_summarization,
            "newsapi_key_set": bool(settings.newsapi_key),
            "articles": [
                {
                    "title": a.title,
                    "description": a.description[:100] if a.description else None,
                    "url": a.url,
                    "source": a.source,
                    "fetched_from": a.fetched_from.value
                }
                for a in articles[:10]
            ]
        }
    except ValueError:
        return {"error": f"Invalid category: {category}. Valid: {[c.value for c in NewsCategory]}"}
    except Exception as e:
        logger.error(f"[DEBUG] Error: {e}", exc_info=True)
        return {"error": str(e), "type": type(e).__name__}

@app.get("/debug/config")
async def debug_config():
    """Debug endpoint: Show current configuration (without secrets)"""
    return {
        "categories": settings.category_list,
        "news_per_category": settings.news_per_category,
        "send_time": settings.send_time,
        "timezone": settings.timezone,
        "ai": {
            "gemini_enabled": bool(settings.gemini_api_key),
            "anthropic_enabled": bool(settings.anthropic_api_key),
            "openai_enabled": bool(settings.openai_api_key),
            "has_any_ai": settings.has_ai_summarization
        },
        "news_apis": {
            "newsapi_enabled": bool(settings.newsapi_key),
            "guardian_enabled": bool(settings.guardian_api_key)
        },
        "whatsapp_group_id": settings.whatsapp_group_id or "NOT SET"
    }

@app.get("/debug/unsent")
async def debug_unsent():
    """Debug endpoint: Show all unsent articles in DB"""
    try:
        # Get unsent articles for each category
        result = {}
        for category_str in settings.category_list:
            try:
                category = NewsCategory(category_str)
                # import pdb; pdb.set_trace()
                unsent = await mongodb.get_unsent_articles(category=category, limit=10)
                result[category_str] = {
                    "count": len(unsent),
                    "articles": [{"title": a.title[:50], "url": a.url} for a in unsent]
                }
            except Exception as e:
                result[category_str] = {"error": str(e)}
        
        # Also get total counts
        total_unsent = await mongodb.db.news.count_documents({"sent": False})
        total_all = await mongodb.db.news.count_documents({})
        
        # DEBUG: Get distinct categories actually in DB
        categories_in_db = await mongodb.db.news.distinct("category")
        
        # DEBUG: Sample one document to see structure
        sample = await mongodb.db.news.find_one({"sent": False})
        sample_info = None
        if sample:
            sample_info = {
                "category": sample.get("category"),
                "category_type": type(sample.get("category")).__name__,
                "sent": sample.get("sent"),
                "sent_type": type(sample.get("sent")).__name__
            }
        
        return {
            "total_documents": total_all,
            "total_unsent": total_unsent,
            "categories_in_db": categories_in_db,
            "sample_document": sample_info,
            "by_category": result
        }
    except Exception as e:
        return {"error": str(e)}

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )