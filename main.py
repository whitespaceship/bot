import os
import asyncio
import logging
from datetime import datetime
import httpx
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import pytz

# Config
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHANNEL_ID = os.getenv("CHANNEL_ID")
SERPAPI_KEY = os.getenv("SERPAPI_KEY")
TIMEZONE = os.getenv("TIMEZONE", "Europe/Belgrade")
SEND_HOUR = int(os.getenv("SEND_HOUR", "8"))
SEND_MINUTE = int(os.getenv("SEND_MINUTE", "0"))

# AI-related keywords for filtering
AI_KEYWORDS = [
    "ai", "artificial intelligence", "chatgpt", "openai", "claude", "anthropic",
    "gemini", "gpt", "llm", "machine learning", "deep learning", "neural",
    "midjourney", "stable diffusion", "dall-e", "sora", "copilot", "perplexity",
    "hugging face", "langchain", "vector", "embedding", "transformer", "diffusion",
    "generative", "prompt", "fine-tuning", "rag", "agent", "automation",
    "robot", "nvidia", "cuda", "gpu", "tensor", "pytorch", "tensorflow",
    "mistral", "llama", "meta ai", "google ai", "microsoft ai", "amazon ai",
    "alexa", "siri", "bard", "bing ai", "runway", "pika", "kling", "heygen",
    "synthesia", "elevenlabs", "whisper", "voice ai", "text to speech",
    "image generation", "video generation", "ai video", "ai image", "ai art",
    "autonomous", "self-driving", "computer vision", "nlp", "natural language",
    "chatbot", "virtual assistant", "ai assistant", "ai tool", "ai app",
    "cursor", "replit", "v0", "bolt", "devin", "cognition", "agentic"
]

# Topics to exclude
EXCLUDE_KEYWORDS = [
    "politics", "election", "trump", "biden", "congress", "senate",
    "sports", "nfl", "nba", "mlb", "football", "basketball", "soccer",
    "celebrity", "kardashian", "taylor swift", "concert", "movie star",
    "gossip", "dating", "divorce", "scandal"
]

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def is_ai_related(text: str) -> bool:
    """Check if text is AI-related."""
    text_lower = text.lower()
    return any(kw in text_lower for kw in AI_KEYWORDS)


def is_excluded(text: str) -> bool:
    """Check if text should be excluded."""
    text_lower = text.lower()
    return any(kw in text_lower for kw in EXCLUDE_KEYWORDS)


async def fetch_trending_now() -> list[dict]:
    """Fetch trending searches from SerpAPI Google Trends Trending Now (new API)."""
    if not SERPAPI_KEY:
        logger.error("Missing SERPAPI_KEY")
        return []
    
    url = "https://serpapi.com/search.json"
    
    # New API format - no frequency parameter, use hours instead
    params = {
        "engine": "google_trends_trending_now",
        "geo": "US",
        "hours": "24",  # Past 24 hours
        "api_key": SERPAPI_KEY
    }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params, timeout=30)
            data = response.json()
            
            if "error" in data:
                logger.error(f"SerpAPI error: {data['error']}")
                return []
            
            results = []
            
            # New API returns trending_searches array
            trending_searches = data.get("trending_searches", [])
            
            for item in trending_searches:
                query = item.get("query", "")
                if not query or is_excluded(query):
                    continue
                
                # Check trend_breakdown for additional context
                trend_breakdown = item.get("trend_breakdown", [])
                is_ai = is_ai_related(query) or any(is_ai_related(t) for t in trend_breakdown)
                
                results.append({
                    "query": query,
                    "is_ai": is_ai,
                    "search_volume": item.get("search_volume", ""),
                    "increase_percentage": item.get("increase_percentage", ""),
                    "trend_breakdown": trend_breakdown,
                    "categories": item.get("categories", [])
                })
            
            return results
            
    except Exception as e:
        logger.error(f"Error fetching trends: {e}")
        return []


async def fetch_tech_trends() -> list[dict]:
    """Fetch tech/science category trends specifically."""
    if not SERPAPI_KEY:
        return []
    
    url = "https://serpapi.com/search.json"
    
    # Category 5 = Sci/Tech
    params = {
        "engine": "google_trends_trending_now",
        "geo": "US",
        "hours": "24",
        "category_id": "5",  # Sci/Tech category
        "api_key": SERPAPI_KEY
    }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.get(url, params=params, timeout=30)
            data = response.json()
            
            if "error" in data:
                logger.warning(f"Tech trends error: {data['error']}")
                return []
            
            results = []
            trending_searches = data.get("trending_searches", [])
            
            for item in trending_searches:
                query = item.get("query", "")
                if not query or is_excluded(query):
                    continue
                
                results.append({
                    "query": query,
                    "is_ai": True,  # Mark all tech trends as AI-related
                    "search_volume": item.get("search_volume", ""),
                    "increase_percentage": item.get("increase_percentage", ""),
                    "trend_breakdown": item.get("trend_breakdown", [])
                })
            
            return results
            
    except Exception as e:
        logger.error(f"Error fetching tech trends: {e}")
        return []


def format_message(trends: list[dict]) -> str:
    """Format trends into Telegram message."""
    now = datetime.now(pytz.timezone(TIMEZONE))
    date_str = now.strftime("%B %d, %Y")
    
    message_parts = [
        f"🔥 <b>AI & Tech Trends Digest</b>",
        f"\n📅 {date_str} | 🇺🇸 United States\n",
        "\n━━━━━━━━━━━━━━━━━━━━━\n"
    ]
    
    # Separate AI and general trends
    ai_trends = [t for t in trends if t.get("is_ai", False)]
    general_trends = [t for t in trends if not t.get("is_ai", False)]
    
    # Remove duplicates
    seen = set()
    ai_trends_unique = []
    for t in ai_trends:
        if t["query"] not in seen:
            seen.add(t["query"])
            ai_trends_unique.append(t)
    
    general_trends_unique = []
    for t in general_trends:
        if t["query"] not in seen:
            seen.add(t["query"])
            general_trends_unique.append(t)
    
    # AI Trends (90%)
    if ai_trends_unique:
        message_parts.append("\n<b>🤖 AI & TECH TRENDS</b>\n\n")
        for i, trend in enumerate(ai_trends_unique[:18], 1):
            query = trend["query"]
            volume = trend.get("search_volume", "")
            increase = trend.get("increase_percentage", "")
            
            # Format stats
            stats_parts = []
            if increase:
                stats_parts.append(f"📈 +{increase}%")
            if volume:
                stats_parts.append(f"📊 {volume:,}" if isinstance(volume, int) else f"📊 {volume}")
            stats_str = " ".join(stats_parts)
            if stats_str:
                stats_str = " " + stats_str
            
            # Google links
            search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            trends_url = f"https://trends.google.com/trends/explore?q={query.replace(' ', '%20')}&geo=US"
            
            message_parts.append(
                f"{i}. <b>{query}</b>{stats_str}\n"
                f"   🔗 <a href='{trends_url}'>Trends</a> | <a href='{search_url}'>Search</a>\n\n"
            )
    else:
        message_parts.append("\n<i>No AI trends detected today</i>\n")
    
    # General Trends (10%)
    if general_trends_unique:
        message_parts.append("\n<b>🌍 GENERAL TRENDS</b>\n\n")
        for i, trend in enumerate(general_trends_unique[:2], 1):
            query = trend["query"]
            volume = trend.get("search_volume", "")
            
            search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            trends_url = f"https://trends.google.com/trends/explore?q={query.replace(' ', '%20')}&geo=US"
            
            volume_str = ""
            if volume:
                volume_str = f" 📊 {volume:,}" if isinstance(volume, int) else f" 📊 {volume}"
            
            message_parts.append(
                f"{i}. <b>{query}</b>{volume_str}\n"
                f"   🔗 <a href='{trends_url}'>Trends</a> | <a href='{search_url}'>Search</a>\n\n"
            )
    
    message_parts.append("━━━━━━━━━━━━━━━━━━━━━")
    message_parts.append("\n<i>Data: Google Trends US via SerpAPI</i>")
    
    return "".join(message_parts)


async def send_telegram_message(text: str) -> bool:
    """Send message to Telegram channel."""
    if not TELEGRAM_TOKEN or not CHANNEL_ID:
        logger.error("Missing TELEGRAM_TOKEN or CHANNEL_ID")
        return False
    
    url = f"https://api.telegram.org/bot{TELEGRAM_TOKEN}/sendMessage"
    
    payload = {
        "chat_id": CHANNEL_ID,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True
    }
    
    try:
        async with httpx.AsyncClient() as client:
            response = await client.post(url, json=payload, timeout=30)
            result = response.json()
            
            if result.get("ok"):
                logger.info("Message sent successfully")
                return True
            else:
                logger.error(f"Telegram API error: {result}")
                return False
    except Exception as e:
        logger.error(f"Error sending message: {e}")
        return False


async def daily_digest():
    """Main function to fetch trends and send digest."""
    logger.info("Starting daily digest...")
    
    # Fetch general trends
    trends = await fetch_trending_now()
    logger.info(f"Fetched {len(trends)} general trends")
    
    # Also fetch tech-specific trends
    tech_trends = await fetch_tech_trends()
    logger.info(f"Fetched {len(tech_trends)} tech trends")
    
    # Merge, prioritizing tech trends
    all_trends = tech_trends + trends
    
    if not all_trends:
        logger.error("Failed to fetch any trends")
        await send_telegram_message("⚠️ Failed to fetch trends today. Will retry tomorrow.")
        return
    
    # Format and send
    message = format_message(all_trends)
    await send_telegram_message(message)
    
    logger.info("Daily digest completed")


async def test_send():
    """Send a test message to verify bot setup."""
    test_message = (
        "✅ <b>AI Trends Bot Connected!</b>\n\n"
        f"🕐 Daily digest will be sent at {SEND_HOUR}:{SEND_MINUTE:02d} ({TIMEZONE})\n"
        "🇺🇸 Tracking: Google Trends US\n"
        "🤖 Focus: AI & Tech trends (90%) + General (10%)\n"
        "⚡ Powered by SerpAPI\n\n"
        "<i>Bot is running and scheduled</i>"
    )
    success = await send_telegram_message(test_message)
    if success:
        logger.info("Test message sent successfully!")
    else:
        logger.error("Failed to send test message")


async def main():
    """Main entry point."""
    logger.info(f"Starting AI Trends Bot...")
    logger.info(f"Timezone: {TIMEZONE}")
    logger.info(f"Scheduled time: {SEND_HOUR}:{SEND_MINUTE:02d}")
    logger.info(f"Channel: {CHANNEL_ID}")
    
    # Send test message on startup
    await test_send()
    
    # Setup scheduler
    scheduler = AsyncIOScheduler(timezone=pytz.timezone(TIMEZONE))
    
    # Schedule daily digest
    scheduler.add_job(
        daily_digest,
        CronTrigger(hour=SEND_HOUR, minute=SEND_MINUTE),
        id='daily_digest',
        name='Daily AI Trends Digest'
    )
    
    scheduler.start()
    logger.info("Scheduler started")
    
    # Keep running
    try:
        while True:
            await asyncio.sleep(3600)
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
        logger.info("Bot stopped")


if __name__ == "__main__":
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--now":
        asyncio.run(daily_digest())
    elif len(sys.argv) > 1 and sys.argv[1] == "--test":
        asyncio.run(test_send())
    else:
        asyncio.run(main())
