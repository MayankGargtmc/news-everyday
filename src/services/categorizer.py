import logging
from typing import List
from ..models.news import NewsArticle, NewsCategory

logger = logging.getLogger(__name__)

class Categorizer:
    """Categorize and filter news articles"""
    
    def __init__(self):
        self.category_keywords = {
            NewsCategory.STARTUPS: [
                'startup', 'entrepreneur', 'venture', 'funding', 'seed', 'series',
                'unicorn', 'vc', 'investor', 'founder', 'business model'
            ],
            NewsCategory.AI: [
                'ai', 'artificial intelligence', 'machine learning', 'deep learning',
                'neural network', 'gpt', 'llm', 'chatbot', 'computer vision',
                'nlp', 'natural language', 'generative', 'model', 'algorithm'
            ],
            NewsCategory.POLITICS: [
                'election', 'government', 'minister', 'parliament', 'congress',
                'party', 'vote', 'policy', 'legislation', 'political', 'democracy',
                'prime minister', 'president', 'cabinet'
            ],
            NewsCategory.SPORTS: [
                'cricket', 'football', 'soccer', 'tennis', 'basketball', 'match',
                'tournament', 'player', 'team', 'league', 'championship', 'olympic',
                'world cup', 'score', 'game'
            ],
            NewsCategory.TECHNOLOGY: [
                'tech', 'technology', 'software', 'hardware', 'app', 'platform',
                'digital', 'innovation', 'gadget', 'smartphone', 'computer',
                'internet', 'cloud', 'cybersecurity', 'blockchain'
            ]
        }
    
    def categorize(self, article: NewsArticle) -> NewsCategory:
        """
        Categorize an article based on title and description
        Returns the best matching category
        """
        text = f"{article.title} {article.description or ''}".lower()
        
        scores = {}
        for category, keywords in self.category_keywords.items():
            score = sum(1 for keyword in keywords if keyword in text)
            scores[category] = score
        
        # Return category with highest score
        best_category = max(scores.items(), key=lambda x: x[1])
        
        if best_category[1] > 0:
            return best_category[0]
        
        # Default to article's assigned category or OTHER
        return article.category if article.category else NewsCategory.OTHER
    
    def filter_duplicates(self, articles: List[NewsArticle]) -> List[NewsArticle]:
        """
        Remove duplicate articles based on title similarity
        """
        seen_titles = set()
        filtered = []
        
        for article in articles:
            # Normalize title for comparison
            normalized_title = self._normalize_title(article.title)
            
            if normalized_title not in seen_titles:
                seen_titles.add(normalized_title)
                filtered.append(article)
        
        logger.info(f"Filtered {len(articles) - len(filtered)} duplicate articles")
        return filtered
    
    def filter_quality(self, articles: List[NewsArticle]) -> List[NewsArticle]:
        """
        Filter out low-quality articles
        """
        filtered = []
        
        for article in articles:
            # Skip if title is too short or generic
            if len(article.title) < 20:
                continue
            
            # Skip if title contains common spam indicators
            spam_indicators = ['click here', 'read more', '[removed]', 'subscribe']
            if any(indicator in article.title.lower() for indicator in spam_indicators):
                continue
            
            filtered.append(article)
        
        logger.info(f"Filtered {len(articles) - len(filtered)} low-quality articles")
        return filtered
    
    def _normalize_title(self, title: str) -> str:
        """Normalize title for duplicate detection"""
        # Remove special characters and extra spaces
        normalized = ''.join(c.lower() for c in title if c.isalnum() or c.isspace())
        normalized = ' '.join(normalized.split())
        return normalized[:100]  # Use first 100 chars for comparison
    
    def sort_by_relevance(
        self, 
        articles: List[NewsArticle], 
        category: NewsCategory
    ) -> List[NewsArticle]:
        """Sort articles by relevance to category"""
        def relevance_score(article: NewsArticle) -> int:
            text = f"{article.title} {article.description or ''}".lower()
            keywords = self.category_keywords.get(category, [])
            return sum(1 for keyword in keywords if keyword in text)
        
        return sorted(articles, key=relevance_score, reverse=True)