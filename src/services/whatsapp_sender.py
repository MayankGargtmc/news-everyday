import httpx
import asyncio
import logging
from typing import List, Dict
from datetime import datetime
from ..models.news import NewsArticle, NewsCategory
from ..config.settings import settings

logger = logging.getLogger(__name__)

class WhatsAppSender:
    def __init__(self):
        self.bridge_url = "http://localhost:3000"
        self.initialized = False
    
    async def initialize(self):
        """Check if WhatsApp bridge is ready"""
        try:
            async with httpx.AsyncClient() as client:
                response = await client.get(f"{self.bridge_url}/health")
                data = response.json()
                self.initialized = data.get('ready', False)
                
                if self.initialized:
                    logger.info("WhatsApp bridge is ready")
                else:
                    logger.warning("WhatsApp bridge is running but not authenticated")
        except Exception as e:
            logger.error(f"Failed to connect to WhatsApp bridge: {e}")
    
    async def send_daily_news(self, articles_by_category: Dict[NewsCategory, List[NewsArticle]]):
        """Send formatted daily news to WhatsApp group"""
        message = self._format_message(articles_by_category)
        
        try:
            await self._send_message(message)
            logger.info("Daily news sent successfully")
        except Exception as e:
            logger.error(f"Failed to send daily news: {e}")
            raise
    
    async def _send_message(self, message: str):
        """Send message via WhatsApp bridge"""
        logger.info(f"Sending message to WhatsApp group: {settings.whatsapp_group_id}")
        logger.info(f"Message length: {len(message)}")
        logger.info(f"Message preview:\n{message[:500]}\n---END PREVIEW---")
        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(
                    f"{self.bridge_url}/send",
                    json={
                        "chatId": settings.whatsapp_group_id,
                        "message": message
                    }
                )
                response.raise_for_status()
                logger.info("Message sent via WhatsApp bridge")
        except Exception as e:
            logger.error(f"Error sending message: {e}")
            # Fallback: save to file
            with open("last_message.txt", "w", encoding="utf-8") as f:
                f.write(message)
            logger.info("Message saved to last_message.txt")
    
    def _format_message(self, articles_by_category: Dict[NewsCategory, List[NewsArticle]]) -> str:
        """Format articles into WhatsApp message"""
        lines = []
        lines.append(f"📰 *Daily News Digest* 📰")
        lines.append(f"_{datetime.now().strftime('%B %d, %Y')}_")
        lines.append("")
        
        # Emoji mapping for categories
        category_emojis = {
            NewsCategory.STARTUPS: "🚀",
            NewsCategory.AI: "🤖",
            NewsCategory.POLITICS: "🏛️",
            NewsCategory.SPORTS: "⚽",
            NewsCategory.TECHNOLOGY: "💻",
            NewsCategory.OTHER: "📌"
        }
        
        for category, articles in articles_by_category.items():
            if not articles:
                continue
            
            emoji = category_emojis.get(category, "📌")
            lines.append(f"{emoji} *{category.value.upper()}*")
            lines.append("")
            
            for i, article in enumerate(articles, 1):
                # Format: numbered list with title and link
                lines.append(f"{i}. {article.title}")
                lines.append(f"   🔗 {article.url}")
                lines.append("")
        
        lines.append("━━━━━━━━━━━━━━━")
        lines.append("_Powered by NewsBot_ 🤖")
        
        return "\n".join(lines)
    
    async def disconnect(self):
        """Disconnect WhatsApp client"""
        if self.client:
            # TODO: Implement disconnect
            logger.info("WhatsApp disconnected")
            self.initialized = False

