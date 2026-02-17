# WhatsApp News Bot 📰🤖

An intelligent news aggregation bot that delivers daily curated news headlines to WhatsApp groups/communities across multiple categories.

## Features ✨

- **Multi-Source News Aggregation**: Fetches from NewsAPI, The Guardian, RSS feeds, and web scraping
- **Smart Categorization**: AI-powered categorization across Startups, AI, Politics, Sports, and Technology
- **Optional AI Summarization**: Uses Claude or GPT for concise, readable headlines
- **Duplicate Detection**: Intelligent filtering to avoid repeated news
- **Scheduled Delivery**: Automated daily delivery at configured time
- **MongoDB Storage**: Tracks sent articles and prevents duplicates
- **RESTful API**: FastAPI-based for easy monitoring and control
- **Modular Architecture**: Clean, maintainable, and extensible code

## Architecture 🏗️

```
┌─────────────┐
│ News Sources│ (NewsAPI, Guardian, RSS, Scraper)
└──────┬──────┘
       ↓
┌──────────────┐
│ News Fetcher │ (Parallel fetching from all sources)
└──────┬───────┘
       ↓
┌──────────────┐
│ Categorizer  │ (Smart categorization & filtering)
└──────┬───────┘
       ↓
┌──────────────┐
│  Summarizer  │ (Optional AI summarization)
└──────┬───────┘
       ↓
┌──────────────┐
│   MongoDB    │ (Store & track articles)
└──────┬───────┘
       ↓
┌──────────────┐
│  Scheduler   │ (Daily automated job)
└──────┬───────┘
       ↓
┌──────────────┐
│   WhatsApp   │ (Deliver to group)
└──────────────┘
```

## Prerequisites 📋

- Python 3.9+
- MongoDB (local or Atlas)
- Node.js 16+ (for WhatsApp integration)
- WhatsApp account (for unofficial API) or WhatsApp Business API access

## Installation 🚀

### 1. Clone and Setup Python Environment

```bash
git clone <your-repo>
cd whatsapp-news-bot

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
```

### 2. Setup MongoDB

**Option A: Local MongoDB**
```bash
# Install MongoDB
# On Ubuntu:
sudo apt install mongodb

# On macOS:
brew install mongodb-community

# Start MongoDB
sudo systemctl start mongodb  # Linux
brew services start mongodb-community  # macOS
```

**Option B: MongoDB Atlas (Cloud - Free)**
1. Go to [MongoDB Atlas](https://www.mongodb.com/cloud/atlas)
2. Create free cluster
3. Get connection string
4. Use in `.env` file

### 3. Get API Keys

**NewsAPI** (Free - 100 requests/day)
- Visit [newsapi.org](https://newsapi.org/)
- Sign up and get API key

**The Guardian API** (Free)
- Visit [The Guardian Open Platform](https://open-platform.theguardian.com/)
- Register for API key

**Optional: AI Summarization**
- **Anthropic Claude**: [console.anthropic.com](https://console.anthropic.com/)
- **OpenAI**: [platform.openai.com](https://platform.openai.com/)

### 4. Setup WhatsApp Integration

**Option A: Unofficial API (whatsapp-web.js)**

Install Node.js dependencies:
```bash
npm init -y
npm install whatsapp-web.js qrcode-terminal express
```

Create `whatsapp_bridge.js`:
```javascript
const { Client, LocalAuth } = require('whatsapp-web.js');
const qrcode = require('qrcode-terminal');
const express = require('express');
const app = express();

const client = new Client({
    authStrategy: new LocalAuth({ dataPath: './whatsapp_session' })
});

client.on('qr', (qr) => {
    console.log('Scan this QR code with WhatsApp:');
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
```

Run the bridge:
```bash
node whatsapp_bridge.js
# Scan QR code with your WhatsApp
```

**Option B: WhatsApp Business API**
- More complex setup
- Requires Meta Business account
- See [WhatsApp Business API docs](https://developers.facebook.com/docs/whatsapp)

### 5. Configure Environment

Copy `.env.example` to `.env` and fill in your credentials:

```bash
cp .env.example .env
nano .env  # or use your favorite editor
```

Example `.env`:
```env
MONGODB_URL=mongodb://localhost:27017
MONGODB_DB_NAME=whatsapp_news_bot

NEWSAPI_KEY=your_actual_newsapi_key
GUARDIAN_API_KEY=your_guardian_key

# Optional - leave empty to skip AI summarization
ANTHROPIC_API_KEY=
OPENAI_API_KEY=

WHATSAPP_GROUP_ID=919876543210-1234567890@g.us
SEND_TIME=08:00
TIMEZONE=Asia/Kolkata

NEWS_PER_CATEGORY=5
CATEGORIES=startups,ai,politics,sports,technology
```

## Usage 💻

### Start the Bot

```bash
# From project root
python -m src.main
```

Or with uvicorn:
```bash
uvicorn src.main:app --reload --host 0.0.0.0 --port 8000
```

### Access API

Visit `http://localhost:8000` for health check

**Available Endpoints:**

- `GET /` - Health check
- `GET /status` - Bot status and statistics
- `POST /trigger-now` - Manually trigger news processing
- `GET /articles/{category}` - Get articles by category
- `DELETE /articles/cleanup?days=30` - Cleanup old articles

### Testing

Trigger immediate news delivery (without waiting for scheduled time):
```bash
curl -X POST http://localhost:8000/trigger-now
```

### Debug

Debug the unsent message 
```bash
curl http://localhost:8000/debug/unsent
```

Check the generated message in `last_message.txt`

### Get WhatsApp Group ID

To find your WhatsApp group ID:
1. Start the WhatsApp bridge
2. Send a message in your group
3. Check console logs for the chat ID
4. It will look like: `919876543210-1234567890@g.us`

## Configuration ⚙️

Edit `.env` to customize:

- **SEND_TIME**: Time to send daily news (24-hour format, e.g., `08:00`)
- **TIMEZONE**: Your timezone (e.g., `Asia/Kolkata`, `America/New_York`)
- **NEWS_PER_CATEGORY**: Number of headlines per category (default: 5)
- **CATEGORIES**: Comma-separated categories to include

## Deployment 🌐

### Deploy to DigitalOcean

1. Create a droplet (Ubuntu 22.04)
2. Install requirements:
```bash
sudo apt update
sudo apt install python3-pip mongodb nginx
```

3. Clone and setup project
4. Create systemd service:

```bash
sudo nano /etc/systemd/system/newsbot.service
```

```ini
[Unit]
Description=WhatsApp News Bot
After=network.target

[Service]
User=your_user
WorkingDirectory=/home/your_user/whatsapp-news-bot
Environment="PATH=/home/your_user/whatsapp-news-bot/venv/bin"
ExecStart=/home/your_user/whatsapp-news-bot/venv/bin/python -m src.main

[Install]
WantedBy=multi-user.target
```

Start service:
```bash
sudo systemctl enable newsbot
sudo systemctl start newsbot
```

### Deploy to Heroku

```bash
# Install Heroku CLI
heroku create your-news-bot

# Add MongoDB addon
heroku addons:create mongolab:sandbox

# Deploy
git push heroku main

# Set environment variables
heroku config:set NEWSAPI_KEY=your_key
heroku config:set SEND_TIME=08:00
```

## Project Structure 📁

```
whatsapp-news-bot/
├── src/
│   ├── config/
│   │   └── settings.py          # Configuration management
│   ├── models/
│   │   └── news.py              # Data models
│   ├── services/
│   │   ├── news_fetcher.py      # Multi-source news fetching
│   │   ├── categorizer.py       # Categorization & filtering
│   │   ├── summarizer.py        # AI summarization
│   │   └── whatsapp_sender.py   # WhatsApp integration
│   ├── database/
│   │   └── mongodb.py           # Database operations
│   ├── utils/
│   │   └── scheduler.py         # Job scheduling
│   └── main.py                  # FastAPI application
├── requirements.txt
├── .env
└── README.md
```

## Troubleshooting 🔧

### WhatsApp Connection Issues
- Make sure QR code is scanned properly
- Check if WhatsApp Web is not open elsewhere
- Try deleting `whatsapp_session` folder and rescanning

### No News Fetched
- Verify API keys are correct
- Check rate limits (NewsAPI free tier: 100/day)
- Try RSS feeds fallback

### MongoDB Connection Failed
- Ensure MongoDB is running: `sudo systemctl status mongodb`
- Check connection string in `.env`
- Verify network access for MongoDB Atlas

### AI Summarization Not Working
- Leave API keys empty to skip summarization
- Check API key validity
- Verify API quotas/credits

## Extending the Bot 🔨

### Add New News Sources

Edit `src/services/news_fetcher.py`:
```python
async def fetch_from_custom_source(self, category: NewsCategory):
    # Your implementation
    pass
```

### Add New Categories

1. Update `NewsCategory` enum in `src/models/news.py`
2. Add keywords in `src/services/categorizer.py`
3. Update `.env` CATEGORIES

### Custom Message Format

Edit `_format_message()` in `src/services/whatsapp_sender.py`

## API Rate Limits ⚠️

- **NewsAPI Free**: 100 requests/day, 1000/month
- **The Guardian**: 500 requests/day
- **RSS Feeds**: Unlimited (but respect server load)
- **Claude API**: Pay-as-you-go
- **OpenAI**: Pay-as-you-go

## Contributing 🤝

Contributions welcome! Please:
1. Fork the repository
2. Create feature branch
3. Commit changes
4. Push to branch
5. Open pull request

## License 📄

MIT License - feel free to use for personal or commercial projects

## Support 💬

Issues? Questions? Open an issue on GitHub!

## Roadmap 🗺️

- [ ] Support for multiple WhatsApp groups
- [ ] Web dashboard for configuration
- [ ] Image support in news
- [ ] User preferences per group
- [ ] Analytics and metrics
- [ ] Docker containerization
- [ ] Telegram bot integration
- [ ] Sentiment analysis

---

Built with ❤️ using FastAPI, MongoDB, and AI