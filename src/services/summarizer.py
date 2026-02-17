from typing import Optional
import logging
from ..config.settings import settings

logger = logging.getLogger(__name__)

class Summarizer:
    """AI-powered summarization service"""
    
    def __init__(self):
        self.anthropic_client = None
        self.openai_client = None
        self.gemini_model = None
        
        # Initialize clients if keys are available
        if settings.anthropic_api_key:
            try:
                from anthropic import Anthropic
                self.anthropic_client = Anthropic(api_key=settings.anthropic_api_key)
                logger.info("Anthropic client initialized")
            except Exception as e:
                logger.error(f"Failed to initialize Anthropic client: {e}")
        
        if settings.gemini_api_key:
            try:
                import google.generativeai as genai
                genai.configure(api_key=settings.gemini_api_key)
                # Use gemini-2.0-flash (free tier, fast)
                self.gemini_model = genai.GenerativeModel('gemini-2.0-flash')
                logger.info("Gemini client initialized")
            except Exception as e:
                logger.error(f"Failed to initialize Gemini client: {e}")
        
        if settings.openai_api_key:
            try:
                from openai import OpenAI
                self.openai_client = OpenAI(api_key=settings.openai_api_key)
                logger.info("OpenAI client initialized")
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI client: {e}")
    
    async def summarize(self, title: str, description: Optional[str] = None) -> str:
        """
        Summarize news article to a concise, understandable headline
        If no AI key is available, returns the original or cleaned up description
        """
        # If no AI clients available, return original
        if not self.anthropic_client and not self.openai_client and not self.gemini_model:
            return self._fallback_summarize(title, description)
        
        # Try Gemini first (free tier friendly)
        if self.gemini_model:
            try:
                return await self._summarize_with_gemini(title, description)
            except Exception as e:
                logger.error(f"Gemini summarization failed: {e}")
        
        # Try Anthropic next (if available)
        if self.anthropic_client:
            try:
                return await self._summarize_with_anthropic(title, description)
            except Exception as e:
                logger.error(f"Anthropic summarization failed: {e}")
        
        # Try OpenAI as fallback
        if self.openai_client:
            try:
                return await self._summarize_with_openai(title, description)
            except Exception as e:
                logger.error(f"OpenAI summarization failed: {e}")
        
        # If all fail, use fallback
        return self._fallback_summarize(title, description)
    
    async def _summarize_with_anthropic(
        self, 
        title: str, 
        description: Optional[str]
    ) -> str:
        """Summarize using Anthropic Claude"""
        content = f"Title: {title}"
        if description:
            content += f"\nDescription: {description}"
        
        prompt = f"""Summarize this news article into a single, concise headline (max 100 characters) that is:
- To the point and easily understandable
- Written in active voice
- Captures the key information
- Suitable for WhatsApp messaging

{content}

Provide ONLY the headline, no explanation."""

        message = self.anthropic_client.messages.create(
            model="claude-sonnet-4-20250514",
            max_tokens=100,
            messages=[{"role": "user", "content": prompt}]
        )
        
        summary = message.content[0].text.strip()
        return summary[:150]  # Ensure reasonable length
    
    async def _summarize_with_gemini(
        self, 
        title: str, 
        description: Optional[str]
    ) -> str:
        """Summarize using Google Gemini"""
        content = f"Title: {title}"
        if description:
            content += f"\nDescription: {description}"
        
        prompt = f"""Summarize this news article into a single, concise headline (max 100 characters) that is:
- To the point and easily understandable
- Written in active voice
- Captures the key information
- Suitable for WhatsApp messaging

{content}

Provide ONLY the headline, no explanation."""

        response = self.gemini_model.generate_content(prompt)
        summary = response.text.strip()
        return summary[:150]
    
    async def _summarize_with_openai(
        self, 
        title: str, 
        description: Optional[str]
    ) -> str:
        """Summarize using OpenAI GPT"""
        content = f"Title: {title}"
        if description:
            content += f"\nDescription: {description}"
        
        prompt = f"""Summarize this news article into a single, concise headline (max 100 characters) that is:
- To the point and easily understandable
- Written in active voice
- Captures the key information
- Suitable for WhatsApp messaging

{content}

Provide ONLY the headline, no explanation."""

        response = self.openai_client.chat.completions.create(
            model="gpt-3.5-turbo",
            messages=[{"role": "user", "content": prompt}],
            max_tokens=100,
            temperature=0.3
        )
        
        summary = response.choices[0].message.content.strip()
        return summary[:150]
    
    def _fallback_summarize(self, title: str, description: Optional[str]) -> str:
        """Fallback summarization without AI"""
        # Use description if available and not too long
        if description and len(description) < 200:
            # Clean up description
            clean_desc = description.strip()
            # Remove common prefixes
            for prefix in ["Read more:", "Continue reading:", "Full story:"]:
                if clean_desc.startswith(prefix):
                    clean_desc = clean_desc[len(prefix):].strip()
            return clean_desc[:150]
        
        # Otherwise return cleaned title
        return title[:150]
    
    def has_ai_capability(self) -> bool:
        """Check if AI summarization is available"""
        return bool(self.anthropic_client or self.openai_client or self.gemini_model)