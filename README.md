# AI Trends Telegram Bot

Daily digest of AI & Tech trends from Google Trends US.

## Features

- 🤖 90% AI/Tech trends, 10% general trends
- 📈 Growth percentages and traffic indicators
- 🔗 Direct links to Google Trends and Search
- ⏰ Scheduled daily at 8:00 AM (configurable)
- 🚫 Auto-filters politics, sports, celebrity gossip

## Quick Deploy to Railway

### 1. Create Telegram Bot
```
1. Message @BotFather on Telegram
2. Send /newbot
3. Save the token
4. Add bot to your channel as admin
```

### 2. Deploy to Railway
```bash
# Install Railway CLI
npm install -g @railway/cli

# Login
railway login

# Init project
railway init

# Deploy
railway up
```

### 3. Set Environment Variables

In Railway dashboard → Variables:

| Variable | Value | Required |
|----------|-------|----------|
| `TELEGRAM_TOKEN` | Your bot token | ✅ |
| `CHANNEL_ID` | `@yourchannel` or `-100xxx` | ✅ |
| `TIMEZONE` | `Europe/Belgrade` | ❌ |
| `SEND_HOUR` | `8` | ❌ |
| `SEND_MINUTE` | `0` | ❌ |

## Commands

```bash
# Run scheduled bot (default)
python main.py

# Send digest immediately
python main.py --now

# Send test message
python main.py --test
```

## AI Keywords Tracked

The bot monitors trends related to:
- LLMs: ChatGPT, Claude, Gemini, GPT, Llama, Mistral
- Image/Video: Midjourney, DALL-E, Sora, Runway, Pika
- Companies: OpenAI, Anthropic, Google AI, Meta AI
- Tech: Machine Learning, Neural Networks, Transformers
- Tools: Cursor, Copilot, Perplexity, LangChain
- Hardware: NVIDIA, CUDA, GPU, Tensor

## Sample Output

```
🔥 AI & Tech Trends Digest
📅 December 19, 2024 | 🇺🇸 United States

━━━━━━━━━━━━━━━━━━━━━

🤖 AI & TECH TRENDS

1. ChatGPT o1 📈 +250%
   🔗 Trends | Search

2. Sora video generator 📊 100K+
   🔗 Trends | Search

...

🌍 GENERAL TRENDS

1. Some general topic 📊 50K+
   🔗 Trends | Search

━━━━━━━━━━━━━━━━━━━━━
Data: Google Trends US
```

## Local Development

```bash
# Create venv
python -m venv venv
source venv/bin/activate  # or venv\Scripts\activate on Windows

# Install deps
pip install -r requirements.txt

# Copy env
cp .env.example .env
# Edit .env with your values

# Test
python main.py --test

# Run digest now
python main.py --now
```
