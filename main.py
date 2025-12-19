import os
import asyncio
import logging
from datetime import datetime
from typing import Optional
import httpx
from pytrends.request import TrendReq
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger
import pytz

# Config
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")
CHANNEL_ID = os.getenv("CHANNEL_ID")  # @username or -100xxx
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


def get_trending_searches() -> list[dict]:
    """Fetch trending searches from Google Trends US."""
    try:
        pytrends = TrendReq(hl='en-US', tz=360)
        
        # Get real-time trending searches
        trending_df = pytrends.trending_searches(pn='united_states')
        
        results = []
        for idx, row in trending_df.iterrows():
            query = row[0]
            if is_excluded(query):
                continue
            
            results.append({
                "query": query,
                "is_ai": is_ai_related(query),
                "rank": idx + 1
            })
        
        return results
    except Exception as e:
        logger.error(f"Error fetching trending searches: {e}")
        return []


def get_realtime_trends() -> list[dict]:
    """Fetch real-time trending topics with more details."""
    try:
        pytrends = TrendReq(hl='en-US', tz=360)
        
        # Get trending topics by category
        # Category 5 = Computers & Electronics (closest to AI/Tech)
        results = []
        
        try:
            realtime = pytrends.realtime_trending_searches(pn='US')
            
            for idx, row in realtime.iterrows():
                title = row.get('title', row.get('entityNames', ['Unknown'])[0] if 'entityNames' in row else 'Unknown')
                if isinstance(title, list):
                    title = title[0] if title else 'Unknown'
                
                if is_excluded(str(title)):
                    continue
                
                # Extract available data
                result = {
                    "query": str(title),
                    "is_ai": is_ai_related(str(title)),
                    "articles": row.get('articles', []),
                }
                
                # Try to get traffic/growth info
                if 'formattedTraffic' in row:
                    result["traffic"] = row['formattedTraffic']
                
                results.append(result)
                
        except Exception as e:
            logger.warning(f"Realtime trends failed, using basic trending: {e}")
            return get_trending_searches()
        
        return results
        
    except Exception as e:
        logger.error(f"Error fetching realtime trends: {e}")
        return []


def get_interest_over_time(keywords: list[str]) -> dict:
    """Get interest over time for specific keywords to detect spikes."""
    try:
        pytrends = TrendReq(hl='en-US', tz=360)
        
        # Process in batches of 5 (API limit)
        all_results = {}
        for i in range(0, len(keywords), 5):
            batch = keywords[i:i+5]
            pytrends.build_payload(batch, timeframe='now 7-d', geo='US')
            
            interest = pytrends.interest_over_time()
            if not interest.empty:
                for kw in batch:
                    if kw in interest.columns:
                        values = interest[kw].values
                        if len(values) >= 2:
                            recent = values[-1]
                            previous = values[-2] if values[-2] > 0 else 1
                            growth = ((recent - previous) / previous) * 100
                            all_results[kw] = {
                                "current": int(recent),
                                "growth": round(growth, 1)
                            }
        
        return all_results
    except Exception as e:
        logger.error(f"Error getting interest over time: {e}")
        return {}


def format_message(trends: list[dict]) -> str:
    """Format trends into Telegram message."""
    now = datetime.now(pytz.timezone(TIMEZONE))
    date_str = now.strftime("%B %d, %Y")
    
    message_parts = [
        f"🔥 <b>AI & Tech Trends Digest</b>",
        f"📅 {date_str} | 🇺🇸 United States\n",
        "━━━━━━━━━━━━━━━━━━━━━\n"
    ]
    
    # Separate AI and general trends
    ai_trends = [t for t in trends if t.get("is_ai", False)]
    general_trends = [t for t in trends if not t.get("is_ai", False)]
    
    # AI Trends (90%)
    if ai_trends:
        message_parts.append("<b>🤖 AI & TECH TRENDS</b>\n")
        for i, trend in enumerate(ai_trends[:18], 1):  # 90% = ~18 of 20
            query = trend["query"]
            traffic = trend.get("traffic", "")
            growth = trend.get("growth", "")
            
            # Format growth indicator
            growth_str = ""
            if growth:
                if isinstance(growth, (int, float)) and growth > 0:
                    growth_str = f" 📈 +{growth}%"
                elif traffic:
                    growth_str = f" 📊 {traffic}"
            elif traffic:
                growth_str = f" 📊 {traffic}"
            
            # Google search link
            search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            trends_url = f"https://trends.google.com/trends/explore?q={query.replace(' ', '%20')}&geo=US"
            
            message_parts.append(
                f"{i}. <b>{query}</b>{growth_str}\n"
                f"   🔗 <a href='{trends_url}'>Trends</a> | <a href='{search_url}'>Search</a>\n"
            )
    
    # General Trends (10%)
    if general_trends:
        message_parts.append("\n<b>🌍 GENERAL TRENDS</b>\n")
        for i, trend in enumerate(general_trends[:2], 1):  # 10% = ~2 of 20
            query = trend["query"]
            traffic = trend.get("traffic", "")
            
            search_url = f"https://www.google.com/search?q={query.replace(' ', '+')}"
            trends_url = f"https://trends.google.com/trends/explore?q={query.replace(' ', '%20')}&geo=US"
            
            traffic_str = f" 📊 {traffic}" if traffic else ""
            
            message_parts.append(
                f"{i}. <b>{query}</b>{traffic_str}\n"
                f"   🔗 <a href='{trends_url}'>Trends</a> | <a href='{search_url}'>Search</a>\n"
            )
    
    message_parts.append("\n━━━━━━━━━━━━━━━━━━━━━")
    message_parts.append("\n<i>Data: Google Trends US</i>")
    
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
    
    # Fetch trends
    trends = get_realtime_trends()
    
    if not trends:
        logger.warning("No trends fetched, trying basic method...")
        trends = get_trending_searches()
    
    if not trends:
        logger.error("Failed to fetch any trends")
        await send_telegram_message("⚠️ Failed to fetch trends today. Will retry tomorrow.")
        return
    
    # Try to get growth data for AI keywords found in trends
    ai_queries = [t["query"] for t in trends if t.get("is_ai")][:10]
    if ai_queries:
        growth_data = get_interest_over_time(ai_queries)
        for trend in trends:
            if trend["query"] in growth_data:
                trend["growth"] = growth_data[trend["query"]].get("growth", 0)
    
    # Format and send
    message = format_message(trends)
    await send_telegram_message(message)
    
    logger.info("Daily digest completed")


async def test_send():
    """Send a test message to verify bot setup."""
    test_message = (
        "✅ <b>AI Trends Bot Connected!</b>\n\n"
        f"🕐 Daily digest will be sent at {SEND_HOUR}:{SEND_MINUTE:02d} ({TIMEZONE})\n"
        "🇺🇸 Tracking: Google Trends US\n"
        "🤖 Focus: AI & Tech trends (90%) + General (10%)\n\n"
        "<i>Use /digest command to trigger manual update</i>"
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
            await asyncio.sleep(3600)  # Sleep for 1 hour
    except (KeyboardInterrupt, SystemExit):
        scheduler.shutdown()
        logger.info("Bot stopped")


if __name__ == "__main__":
    # Check if running as one-time execution or scheduled
    import sys
    
    if len(sys.argv) > 1 and sys.argv[1] == "--now":
        # Run digest immediately
        asyncio.run(daily_digest())
    elif len(sys.argv) > 1 and sys.argv[1] == "--test":
        # Send test message only
        asyncio.run(test_send())
    else:
        # Run scheduled bot
        asyncio.run(main())
