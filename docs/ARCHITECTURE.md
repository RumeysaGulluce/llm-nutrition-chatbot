# Architecture Overview

Simple explanation of how the system works.

## System Flow

```
User Message
    ↓
REST API (Django)
    ↓
Celery Task (async)
    ↓
┌─────────────────────────┐
│  Parallel Processing    │
├─────────────────────────┤
│  1. MCP Analyzers (5x)  │  ← Analyze message
│  2. Chatbot (GPT-4)     │  ← Generate response
└─────────────────────────┘
    ↓
MongoDB (save) + Redis (cache)
    ↓
Return to User
```

## Components

### 1. REST API

**File:** `apps/chatbot/views.py`

- Receives HTTP requests
- Validates input
- Returns JSON responses
- 7 endpoints (see API.md)

### 2. Task Queue

**File:** `apps/chatbot/tasks.py`

- Celery for background processing
- Runs MCP analysis + bot response in parallel
- Async/await for speed

### 3. MCP Analyzers

**File:** `apps/chatbot/mcp_analyzers.py`

5 independent analyzers that run in parallel:

1. Fruits & Vegetables detector
2. Hydration detector
3. Balanced Meals detector
4. Processed Foods detector
5. Meal Timing detector

Each analyzer:
- Uses GPT-4-mini
- Analyzes user message independently
- Returns: detected (bool), confidence (float), evidence (string)

### 4. Chatbot

**File:** `apps/chatbot/bot.py`

- Uses GPT-4 for conversation
- Generates natural follow-up questions
- Sees MCP results but doesn't expose them to user
- Ends conversation after 5-7 turns

### 5. Scorer

**File:** `apps/chatbot/scorer.py`

- Runs at conversation end
- Analyzes all messages + MCP results
- Generates scores (0-100) for each category
- Uses GPT-4-mini

### 6. Memory Manager

**File:** `apps/chatbot/memory_mongodb.py`

- MongoDB for permanent storage
- Redis for caching (last 10 messages)
- Stores: conversations, messages, MCP results, scores

## Data Flow

### Starting a Conversation

```
User → POST /conversations
     → Create conversation in MongoDB
     → Bot generates opening message
     → Return conversation_id + bot_message
```

### Sending a Message

```
User → POST /conversations/{id}/messages
     → Save user message to MongoDB
     → Trigger Celery task
     → Run 5 MCP analyzers in parallel (1.5s)
     → Generate bot response with GPT-4 (1s)
     → Save bot message + MCP results
     → Return bot_response + mcp_analysis
```

### Getting Scores

```
User → GET /conversations/{id}/score
     → Check if conversation completed
     → Return final scores from MongoDB
```

## Technology Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| API | Django + DRF | HTTP endpoints |
| Queue | Celery | Background tasks |
| AI | OpenAI GPT-4 | Conversation |
| AI | OpenAI GPT-4-mini | Analysis & Scoring |
| Database | MongoDB | Permanent storage |
| Cache | Redis | Fast access |
| Container | Docker | Easy deployment |

## Database Schema

### MongoDB Collections

**conversations:**
```json
{
    "_id": "uuid",
    "session_id": "string",
    "status": "active | completed",
    "current_turn": 3,
    "final_score": null,
    "created_at": "datetime",
    "updated_at": "datetime",
    "messages": [
        {
            "role": "user | assistant",
            "content": "message text",
            "mcp_analysis": { ... },
            "timestamp": "datetime"
        }
    ],
    "scores": [
        {
            "category": "fruits_vegetables",
            "score": 75,
            "evidence": "...",
            "reasoning": "..."
        }
    ]
}
```

### Redis Cache

**Key pattern:** `conversation:{id}:messages`

**Value:** JSON array of last 10 messages

**TTL:** 24 hours

## Performance

### Optimization Strategies

1. **Parallel Processing**: 5 MCP analyzers run simultaneously
2. **Redis Caching**: Recent messages cached for fast access
3. **Async/Await**: Non-blocking I/O operations
4. **Celery Workers**: Multiple workers for concurrent users

### Typical Response Times

- Start conversation: ~200ms
- Send message: 2-4 seconds
  - MCP analysis: ~1.5s (5 parallel)
  - Bot response: ~1s
  - Database: ~100ms
- Get scores: ~50ms

## Scaling Considerations

### Current Capacity

- Single server: ~50 concurrent users
- Limited by OpenAI API rate limits

### How to Scale

1. **Horizontal Scaling**
   - Add more Celery workers
   - Add more Redis instances (sharding)
   - MongoDB replica sets

2. **Caching**
   - Cache bot responses for common patterns
   - Cache MCP analysis results

3. **Rate Limiting**
   - Implement per-user rate limits
   - Queue management for fairness

## Security

### Current

- Environment variables for secrets
- Input validation
- Django ORM (SQL injection protection)

### Production TODO

- [ ] JWT authentication
- [ ] API rate limiting
- [ ] HTTPS/SSL
- [ ] CORS configuration
- [ ] API key management
- [ ] Logging & monitoring

## Error Handling

### Levels

1. **API Level**: Try-catch, return error JSON
2. **Task Level**: Celery retry logic
3. **AI Level**: Fallback responses if API fails
4. **Database Level**: Connection pooling, retries

### Example

```python
try:
    mcp_results = await mcp_analyzer.analyze(message)
except OpenAIError:
    # Fallback: return default analysis
    mcp_results = default_analysis()
except Exception as e:
    logger.error(f"Unexpected error: {e}")
    return error_response()
```

## Design Decisions

### Why MongoDB?

- Flexible schema for conversation data
- Easy to store nested MCP results
- Good for document-based structure
- Native JSON support

### Why 5 Separate Analyzers?

- Independence: Each can evolve separately
- Parallelism: Run all at once
- Clarity: Easy to debug specific category
- Scalability: Can be separate services

### Why GPT-4 + GPT-4-mini?

- GPT-4: Best conversation quality
- GPT-4-mini: Faster, cheaper for analysis
- Cost optimization: $0.145 per conversation

### Why Celery?

- Async processing: Don't block API
- Reliability: Retry failed tasks
- Scalability: Add workers easily
- Monitoring: Built-in task tracking

## Future Improvements

### Short Term

- [ ] Streaming responses (real-time tokens)
- [ ] Multi-language support
- [ ] Custom scoring weights

### Long Term

- [ ] Voice input/output
- [ ] Mobile app
- [ ] Personalized recommendations
- [ ] Integration with health apps

---

**Version:** 1.0.0  
**Last Updated:** 2024
