import requests
import feedparser
from bs4 import BeautifulSoup
from datetime import datetime, timedelta
from typing import List, Optional
import logging
from ..models.news import NewsArticle, NewsCategory, NewsSource
from ..config.settings import settings

logger = logging.getLogger(__name__)

class NewsFetcher:
    """Fetch news from multiple sources"""
    
    def __init__(self):
        self.session = requests.Session()
        self.session.headers.update({
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
        })
    
    async def fetch_all(self, category: NewsCategory) -> List[NewsArticle]:
        """Fetch news from all available sources"""
        articles = []
        
        # Try NewsAPI first
        if settings.newsapi_key:
            articles.extend(await self.fetch_from_newsapi(category))
        
        # Try Guardian API
        if settings.guardian_api_key:
            articles.extend(await self.fetch_from_guardian(category))
        
        # Fallback to RSS feeds
        if len(articles) < settings.news_per_category:
            articles.extend(await self.fetch_from_rss(category))
        
        # Last resort: web scraping
        if len(articles) < settings.news_per_category:
            articles.extend(await self.fetch_from_scraping(category))
        
        return articles[:settings.news_per_category * 2]  # Get extra for filtering
    
    async def fetch_from_newsapi(self, category: NewsCategory) -> List[NewsArticle]:
        """Fetch news from NewsAPI"""
        try:
            query = self._get_query_for_category(category)
            url = "https://newsapi.org/v2/everything"
            
            params = {
                'q': query,
                'apiKey': settings.newsapi_key,
                'language': 'en',
                'sortBy': 'publishedAt',
                'pageSize': settings.news_per_category,
                'from': (datetime.now() - timedelta(days=1)).isoformat()
            }
            
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            articles = []
            for article in data.get('articles', []):
                if not article.get('title') or article['title'] == '[Removed]':
                    continue
                
                articles.append(NewsArticle(
                    title=article['title'],
                    description=article.get('description'),
                    url=article['url'],
                    source=article['source']['name'],
                    category=category,
                    published_at=datetime.fromisoformat(
                        article['publishedAt'].replace('Z', '+00:00')
                    ),
                    fetched_from=NewsSource.NEWSAPI
                ))
            
            logger.info(f"Fetched {len(articles)} articles from NewsAPI for {category}")
            return articles
        
        except Exception as e:
            logger.error(f"Error fetching from NewsAPI: {e}")
            return []
    
    async def fetch_from_guardian(self, category: NewsCategory) -> List[NewsArticle]:
        """Fetch news from The Guardian API"""
        try:
            section = self._get_guardian_section(category)
            url = "https://content.guardianapis.com/search"
            
            params = {
                'api-key': settings.guardian_api_key,
                'section': section,
                'page-size': settings.news_per_category,
                'order-by': 'newest',
                'show-fields': 'headline,trailText,shortUrl'
            }
            
            response = self.session.get(url, params=params, timeout=10)
            response.raise_for_status()
            data = response.json()
            
            articles = []
            for item in data.get('response', {}).get('results', []):
                fields = item.get('fields', {})
                articles.append(NewsArticle(
                    title=fields.get('headline', item.get('webTitle')),
                    description=fields.get('trailText'),
                    url=fields.get('shortUrl', item.get('webUrl')),
                    source='The Guardian',
                    category=category,
                    published_at=datetime.fromisoformat(
                        item['webPublicationDate'].replace('Z', '+00:00')
                    ),
                    fetched_from=NewsSource.GUARDIAN
                ))
            
            logger.info(f"Fetched {len(articles)} articles from Guardian for {category}")
            return articles
        
        except Exception as e:
            logger.error(f"Error fetching from Guardian: {e}")
            return []
    
    async def fetch_from_rss(self, category: NewsCategory) -> List[NewsArticle]:
        """Fetch news from RSS feeds"""
        try:
            feed_urls = self._get_rss_feeds(category)
            articles = []
            
            for feed_url in feed_urls:
                try:
                    feed = feedparser.parse(feed_url)
                    
                    for entry in feed.entries[:settings.news_per_category]:
                        published = entry.get('published_parsed') or entry.get('updated_parsed')
                        pub_date = datetime(*published[:6]) if published else datetime.now()
                        
                        articles.append(NewsArticle(
                            title=entry.title,
                            description=entry.get('summary', ''),
                            url=entry.link,
                            source=feed.feed.get('title', 'RSS Feed'),
                            category=category,
                            published_at=pub_date,
                            fetched_from=NewsSource.RSS
                        ))
                except Exception as e:
                    logger.error(f"Error parsing RSS feed {feed_url}: {e}")
                    continue
            
            logger.info(f"Fetched {len(articles)} articles from RSS for {category}")
            return articles
        
        except Exception as e:
            logger.error(f"Error fetching from RSS: {e}")
            return []
    
    async def fetch_from_scraping(self, category: NewsCategory) -> List[NewsArticle]:
        """Fallback web scraping (basic implementation)"""
        try:
            # Example: Scrape Google News
            query = self._get_query_for_category(category)
            url = f"https://news.google.com/search?q={query}&hl=en-IN&gl=IN&ceid=IN:en"
            
            response = self.session.get(url, timeout=10)
            response.raise_for_status()
            
            soup = BeautifulSoup(response.content, 'html.parser')
            articles = []
            
            # This is a basic example - Google News structure changes frequently
            for article in soup.select('article')[:settings.news_per_category]:
                try:
                    title_elem = article.select_one('h3, h4')
                    link_elem = article.select_one('a')
                    
                    if title_elem and link_elem:
                        articles.append(NewsArticle(
                            title=title_elem.get_text(strip=True),
                            description=None,
                            url=f"https://news.google.com{link_elem['href'][1:]}",
                            source='Google News',
                            category=category,
                            published_at=datetime.now(),
                            fetched_from=NewsSource.SCRAPER
                        ))
                except Exception as e:
                    continue
            
            logger.info(f"Scraped {len(articles)} articles for {category}")
            return articles
        
        except Exception as e:
            logger.error(f"Error scraping news: {e}")
            return []
    
    def _get_query_for_category(self, category: NewsCategory) -> str:
        """Get search query for category"""
        queries = {
            NewsCategory.STARTUPS: "startups OR entrepreneurship OR venture capital",
            NewsCategory.AI: "artificial intelligence OR machine learning OR AI",
            NewsCategory.POLITICS: "politics OR government OR election",
            NewsCategory.SPORTS: "sports OR cricket OR football",
            NewsCategory.TECHNOLOGY: "technology OR tech OR innovation",
        }
        return queries.get(category, category.value)
    
    def _get_guardian_section(self, category: NewsCategory) -> str:
        """Map category to Guardian section"""
        mapping = {
            NewsCategory.STARTUPS: "business",
            NewsCategory.AI: "technology",
            NewsCategory.POLITICS: "politics",
            NewsCategory.SPORTS: "sport",
            NewsCategory.TECHNOLOGY: "technology",
        }
        return mapping.get(category, "news")
    
    def _get_rss_feeds(self, category: NewsCategory) -> List[str]:
        """Get RSS feed URLs for category"""
        feeds = {
            NewsCategory.STARTUPS: [
                "https://techcrunch.com/feed/",
                "https://www.entrepreneur.com/latest.rss"
            ],
            NewsCategory.AI: [
                "https://www.artificialintelligence-news.com/feed/",
                "https://venturebeat.com/category/ai/feed/"
            ],
            NewsCategory.POLITICS: [
                "https://feeds.bbci.co.uk/news/politics/rss.xml",
                "https://www.thehindu.com/news/national/feeder/default.rss"
            ],
            NewsCategory.SPORTS: [
                "https://www.espn.com/espn/rss/news",
                "https://feeds.bbci.co.uk/sport/rss.xml"
            ],
            NewsCategory.TECHNOLOGY: [
                "https://www.theverge.com/rss/index.xml",
                "https://techcrunch.com/feed/"
            ]
        }
        return feeds.get(category, [])