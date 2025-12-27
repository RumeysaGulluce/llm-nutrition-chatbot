# Healthy Eating Chatbot

AI-powered chatbot that has natural conversations about eating habits and scores users on 5 nutrition categories.

## What Does It Do?

- Has natural conversations with users about their eating habits
- Analyzes responses in real-time across 5 nutrition categories
- Provides detailed scores (0-100) at the end of conversation
- Users don't know they're being scored (natural conversation flow)

## 5 Nutrition Categories

1. **Fruits & Vegetables** - Consumption frequency and variety
2. **Hydration** - Water and fluid intake
3. **Balanced Meals** - Protein, carbs, and fat balance
4. **Processed Foods** - Awareness of avoiding processed foods
5. **Meal Timing** - Regular meal times and skipping habits

## Quick Start (5 Minutes)

### Requirements

- Docker Desktop
- OpenAI API key ([get one here](https://platform.openai.com/api-keys))

### Setup

```bash
# 1. Create environment file
cp .env.example .env

# 2. Edit .env and add your OpenAI API key
nano .env
# or use any text editor: code .env, vim .env, etc.
```

**Add your API key to .env file:**
```env
OPENAI_API_KEY=sk-your-actual-api-key-here
```

**How to get an OpenAI API key:**
1. Go to [OpenAI Platform](https://platform.openai.com/api-keys)
2. Sign up or log in
3. Click "Create new secret key"
4. Copy the key (starts with `sk-`)
5. Paste it in your `.env` file

```bash
# 3. Start all services
docker-compose up -d

# 4. Check health
curl http://localhost:8000/api/v1/health
```

Done! The system is now running on `http://localhost:8000`

## How to Use

### Option 1: Web Interface (Easiest)

Open the web interface in your browser:

```bash
# From project directory
open ui.html

# Or with full path
open /ui.html

# Windows
start ui.html

# Linux
xdg-open ui.html
```

Or simply **double-click** the `ui.html` file in Finder/Explorer.

Then click "Start" to begin chatting!

### Option 2: API (For Developers)

**Start a conversation:**
```bash
curl -X POST http://localhost:8000/api/v1/conversations
```

**Send a message:**
```bash
curl -X POST http://localhost:8000/api/v1/conversations/{conversation_id}/messages \
  -H "Content-Type: application/json" \
  -d '{"message": "I eat 3 meals a day"}'
```

**Get final scores:**
```bash
curl http://localhost:8000/api/v1/conversations/{conversation_id}/score
```

## Project Structure

```
chatbot/
├── apps/chatbot/           # Main application
│   ├── prompts/           # AI prompts (separate files)
│   ├── schemas/           # Response formats
│   ├── bot.py            # Chatbot logic (GPT-4)
│   ├── mcp_analyzers.py  # 5 analysis tools (GPT-4-mini)
│   ├── scorer.py         # Scoring system
│   ├── models.py         # Database models
│   └── views.py          # REST API endpoints
├── config/                # Django configuration
├── tests/                 # Test files
├── ui.html               # Web interface
├── docker-compose.yml    # Docker services
└── requirements.txt      # Python dependencies
```

## Tech Stack

- **Backend:** Django 5.0 + Django REST Framework
- **Database:** MongoDB 7.0
- **Cache:** Redis 7.0
- **Queue:** Celery 5.3
- **AI:** OpenAI GPT-4 + GPT-4-mini
- **Container:** Docker + Docker Compose

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/v1/conversations` | Start new conversation |
| POST | `/api/v1/conversations/{id}/messages` | Send message |
| GET | `/api/v1/conversations/{id}` | Get conversation details |
| GET | `/api/v1/conversations` | List all conversations |
| GET | `/api/v1/conversations/{id}/score` | Get final scores |
| DELETE | `/api/v1/conversations/{id}` | Delete conversation |
| GET | `/api/v1/health` | Health check |

## Common Commands

```bash
# Start services
docker-compose up -d

# View logs
docker-compose logs -f

# Stop services
docker-compose down

# Restart a service
docker-compose restart web

# Access MongoDB shell
docker-compose exec mongodb mongosh
```

## Troubleshooting

### "Connection refused" error

```bash
# Check if containers are running
docker-compose ps

# Restart all services
docker-compose restart
```

### "OpenAI API Error"

- Check your API key in `.env` file
- Make sure you have credits in your OpenAI account
- Restart services: `docker-compose restart web celery`

### Slow response times

- Check your internet connection
- OpenAI API might be slow
- Check container resources: `docker stats`

## Performance

- **Start conversation:** ~200ms
- **Message processing:** 2-4 seconds
  - Analysis: ~1.5s (5 tools parallel)
  - Bot response: ~1s
  - Database: ~100ms
- **Get scores:** ~50ms

## Cost

- **Per conversation:** ~$0.145 (7 turns average)
- **1000 conversations/day:** ~$4.35/day

Models used:
- Chatbot: `gpt-4o` (better conversation quality)
- Analysis: `gpt-4o-mini` (5 parallel analyzers)
- Scoring: `gpt-4o-mini` (final evaluation)

## Development

### Run tests

```bash
# All tests
docker-compose exec web pytest

# Specific test file
docker-compose exec web pytest tests/test_chatbot.py

# With coverage
docker-compose exec web pytest --cov=apps/chatbot
```

### Local development (without Docker)

See [LOCAL_SETUP.md](LOCAL_SETUP.md) for instructions.

## Environment Variables

All configuration is done through the `.env` file. Copy from template and customize:

```bash
cp .env.example .env
```

**Required variables:**

```env
# OpenAI API (REQUIRED)
# Get your key from: https://platform.openai.com/api-keys
OPENAI_API_KEY=sk-your-actual-openai-api-key-here

# MongoDB (default values work with Docker)
MONGODB_HOST=mongodb
MONGODB_PORT=27017
MONGODB_DB=chatbot_db

# Redis (default values work with Docker)
REDIS_HOST=redis
REDIS_PORT=6379

# Django (change SECRET_KEY in production)
SECRET_KEY=your-secret-key-change-in-production
DEBUG=True
ALLOWED_HOSTS=localhost,127.0.0.1
```

**Important:**
- Never commit `.env` file to git (already in .gitignore)
- Change `SECRET_KEY` before deploying to production
- Keep your `OPENAI_API_KEY` private

## Features

- Natural language conversation with GPT-4
- Real-time analysis of 5 nutrition categories
- Parallel processing (5 analyzers run simultaneously)
- Streaming responses (tokens appear as they're generated)
- MongoDB for flexible data storage
- Redis caching for fast access
- Celery for background tasks
- RESTful API
- Web interface included
- Docker containerization

## How It Works

1. User starts a conversation
2. Bot asks questions about eating habits (5-7 turns)
3. Each user message is analyzed by 5 tools in parallel:
   - Fruits & Vegetables detector
   - Hydration detector
   - Balanced Meals detector
   - Processed Foods detector
   - Meal Timing detector
4. Bot generates natural follow-up questions
5. After 5-7 turns, conversation ends
6. System calculates final scores (0-100 for each category)
7. User receives detailed nutrition assessment

## Example Conversation

```
Bot: Hello! I'd like to talk about your eating habits. 
     What does a typical day of meals look like for you?

User: I eat 3 meals a day, usually breakfast, lunch, and dinner.

Bot: Great! You have a regular meal schedule. 
     What do you typically have for breakfast?

User: Usually eggs, cheese, and bread.

Bot: Good protein sources! How about fruits and vegetables? 
     Do you include them in your meals?

User: I have a salad with lunch and sometimes fruit as a snack.

Bot: Excellent! And how much water do you drink throughout the day?

User: I try to drink 2 liters of water daily.

Bot: That's great hydration! Last question - how often do you 
     consume processed foods like fast food or packaged snacks?

User: I try to avoid them, maybe once a week.

Bot: Thank you for sharing! Here are your nutrition scores:

Final Scores (Total: 78/100)
- Fruits & Vegetables: 75/100
- Hydration: 85/100
- Balanced Meals: 70/100
- Processed Foods: 80/100
- Meal Timing: 80/100
```

## License

MIT License

## Contributing

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Submit a pull request

## Support

For issues or questions, please open an issue on GitHub.

---

**Version:** 1.0.0  
**Last Updated:** 2024
