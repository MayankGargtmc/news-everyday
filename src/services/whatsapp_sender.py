import asyncio
import logging
from typing import List, Dict
from datetime import datetime
from ..models.news import NewsArticle, NewsCategory
from ..config.settings import settings

logger = logging.getLogger(__name__)

class WhatsAppSender:
    """
    Send messages via WhatsApp
    Note: This is a placeholder implementation. 
    For actual implementation, you'll need to:
    1. Install whatsapp-web.js or similar (requires Node.js bridge)
    2. Or use Baileys library with Python wrapper
    3. Or use WhatsApp Business API
    """
    
    def __init__(self):
        self.client = None
        self.initialized = False
    
    async def initialize(self):
        """Initialize WhatsApp client"""
        try:
            # TODO: Implement actual WhatsApp client initialization
            # For now, this is a placeholder
            logger.info("WhatsApp sender initialized (placeholder)")
            self.initialized = True
            
            # Example using whatsapp-web.js via subprocess (requires Node.js setup):
            # import subprocess
            # subprocess.Popen(['node', 'whatsapp_bridge.js'])
            
        except Exception as e:
            logger.error(f"Failed to initialize WhatsApp: {e}")
            raise
    
    async def send_daily_news(self, articles_by_category: Dict[NewsCategory, List[NewsArticle]]):
        """Send formatted daily news to WhatsApp group"""
        if not self.initialized:
            logger.warning("WhatsApp not initialized")
            return
        
        message = self._format_message(articles_by_category)
        
        try:
            await self._send_message(message)
            logger.info("Daily news sent successfully")
        except Exception as e:
            logger.error(f"Failed to send daily news: {e}")
            raise
    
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
    
    async def _send_message(self, message: str):
        """
        Send message to WhatsApp group
        TODO: Implement actual sending logic
        """
        # Placeholder implementation
        logger.info("=" * 50)
        logger.info("MESSAGE TO SEND:")
        logger.info("=" * 50)
        logger.info(message)
        logger.info("=" * 50)
        
        # TODO: Implement actual WhatsApp sending
        # Example with whatsapp-web.js bridge:
        # await self.client.sendMessage(settings.whatsapp_group_id, message)
        
        # For testing, write to file
        with open("last_message.txt", "w", encoding="utf-8") as f:
            f.write(message)
        
        logger.info("Message saved to last_message.txt")
        
        # Simulate delay
        await asyncio.sleep(1)
    
    async def disconnect(self):
        """Disconnect WhatsApp client"""
        if self.client:
            # TODO: Implement disconnect
            logger.info("WhatsApp disconnected")
            self.initialized = False


# Node.js bridge example (save as whatsapp_bridge.js):
"""
const { Client, LocalAuth } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const express = require('express');
const app = express();

const client = new Client({
    authStrategy: new LocalAuth({ dataPath: './whatsapp_session' })
});

client.on('qr', (qr) => {
    qrcode.generate(qr, { small: true });
});

client.on('ready', () => {
    console.log('WhatsApp client is ready!');
});

app.use(express.json());

app.post('/send', async (req, res) => {
    try {
        const { chatId, message } = req.body;
        await client.sendMessage(chatId, message);
        res.json({ success: true });
    } catch (error) {
        res.status(500).json({ error: error.message });
    }
});

app.listen(3000, () => {
    console.log('WhatsApp bridge running on port 3000');
});

client.initialize();
"""