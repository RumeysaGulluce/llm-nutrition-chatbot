# API Documentation

REST API for Healthy Eating Chatbot.

## Base URL

```
http://localhost:8000/api/v1
```

## Quick Reference

| Method | Endpoint | Description |
|--------|----------|-------------|
| GET | `/health` | Health check |
| POST | `/conversations` | Start new conversation |
| POST | `/conversations/{id}/messages` | Send message |
| GET | `/conversations/{id}` | Get conversation details |
| GET | `/conversations` | List conversations |
| GET | `/conversations/{id}/score` | Get final scores |
| DELETE | `/conversations/{id}` | Delete conversation |

## Endpoints

### Health Check

Check service status.

```bash
GET /health
```

**Response:**
```json
{
    "status": "healthy",
    "database": "healthy",
    "version": "1.0.0"
}
```

---

### Start Conversation

Create a new conversation.

```bash
POST /conversations
```

**Response:** `201 Created`
```json
{
    "conversation_id": "123e4567-e89b-12d3-a456-426614174000",
    "session_id": "abc-123",
    "bot_message": "Hello! I'd like to talk about your eating habits..."
}
```

**Example:**
```bash
curl -X POST http://localhost:8000/api/v1/conversations
```

---

### Send Message

Send a user message to active conversation.

```bash
POST /conversations/{conversation_id}/messages
```

**Request Body:**
```json
{
    "message": "I eat 3 meals a day"
}
```

**Response:** `200 OK`
```json
{
    "bot_response": "Great! Tell me more about those meals...",
    "turn_number": 1,
    "is_complete": false,
    "mcp_analysis": {
        "meal_timing": {
            "detected": true,
            "confidence": 0.90,
            "depth": "moderate",
            "evidence": "3 meals a day"
        },
        "hydration": {
            "detected": false,
            "confidence": 0.0,
            "depth": "none"
        }
    }
}
```

**Example:**
```bash
curl -X POST http://localhost:8000/api/v1/conversations/123e4567/messages \
  -H "Content-Type: application/json" \
  -d '{"message": "I eat 3 meals a day"}'
```

**Errors:**
- `400 Bad Request`: Invalid message or conversation already completed
- `404 Not Found`: Conversation not found

---

### Get Conversation

Get conversation details including all messages.

```bash
GET /conversations/{conversation_id}
```

**Response:** `200 OK`
```json
{
    "id": "123e4567-e89b-12d3-a456-426614174000",
    "session_id": "abc-123",
    "status": "active",
    "current_turn": 3,
    "final_score": null,
    "created_at": "2024-01-01T10:00:00Z",
    "updated_at": "2024-01-01T10:05:00Z",
    "messages": [
        {
            "role": "assistant",
            "content": "Hello! I'd like to talk about...",
            "timestamp": "2024-01-01T10:00:00Z"
        },
        {
            "role": "user",
            "content": "I eat 3 meals a day",
            "timestamp": "2024-01-01T10:01:00Z"
        }
    ]
}
```

---

### List Conversations

Get all conversations with optional filtering.

```bash
GET /conversations?status=active&limit=10
```

**Query Parameters:**
- `status` (optional): Filter by status (`active` or `completed`)
- `limit` (optional): Max results (default: 50)

**Response:** `200 OK`
```json
[
    {
        "id": "123e4567",
        "session_id": "abc-123",
        "status": "completed",
        "current_turn": 7,
        "final_score": 78,
        "message_count": 14,
        "created_at": "2024-01-01T10:00:00Z"
    }
]
```

---

### Get Final Scores

Get detailed scores after conversation completes.

```bash
GET /conversations/{conversation_id}/score
```

**Response:** `200 OK`
```json
{
    "total_score": 78,
    "fruits_vegetables": {
        "score": 75,
        "evidence": "User consumes 2-3 portions daily",
        "reasoning": "Good variety and frequency..."
    },
    "hydration": {
        "score": 85,
        "evidence": "Drinks 2 liters of water daily",
        "reasoning": "Adequate hydration..."
    },
    "balanced_meals": {
        "score": 70,
        "evidence": "Includes protein and carbs",
        "reasoning": "Good balance but could improve..."
    },
    "processed_foods": {
        "score": 80,
        "evidence": "Avoids processed foods mostly",
        "reasoning": "Good awareness..."
    },
    "meal_timing": {
        "score": 80,
        "evidence": "3 regular meals daily",
        "reasoning": "Consistent timing..."
    },
    "overall_assessment": "Overall balanced nutrition with room for improvement..."
}
```

**Errors:**
- `400 Bad Request`: Conversation not yet completed
- `404 Not Found`: Conversation not found

---

### Delete Conversation

Delete a conversation and all its data.

```bash
DELETE /conversations/{conversation_id}
```

**Response:** `204 No Content`

---

## MCP Analysis Structure

Each user message includes MCP (Model Context Protocol) analysis results:

```json
{
    "fruits_vegetables": {
        "detected": true,
        "confidence": 0.85,
        "depth": "moderate",
        "evidence": "salad with lunch",
        "signals": ["salad", "lunch"],
        "negative_context": false,
        "awareness_level": "moderate"
    },
    "hydration": { ... },
    "balanced_meals": { ... },
    "processed_foods": { ... },
    "meal_timing": { ... }
}
```

**Fields:**
- `detected`: Boolean - Was category mentioned?
- `confidence`: Float (0.0-1.0) - Detection confidence
- `depth`: String - Detail level: `none`, `superficial`, `moderate`, `deep`
- `evidence`: String - Quote from user message
- `signals`: Array - Detected keywords
- `negative_context`: Boolean - Mentioned in negative way?
- `awareness_level`: String - User awareness: `none`, `low`, `moderate`, `high`

---

## Error Responses

All errors follow this format:

```json
{
    "error": "Error message description"
}
```

**Common Status Codes:**
- `200 OK`: Success
- `201 Created`: Resource created
- `204 No Content`: Success, no data returned
- `400 Bad Request`: Invalid request
- `404 Not Found`: Resource not found
- `500 Internal Server Error`: Server error

---

## Rate Limiting

Currently no rate limiting. For production, implement:
- 100 requests per minute per IP
- 10 conversation starts per hour per IP

---

## Authentication

Currently no authentication required. For production, implement:
- JWT tokens
- API keys
- OAuth2

---

## Examples

### Complete Conversation Flow

```bash
# 1. Start conversation
CONV_ID=$(curl -X POST http://localhost:8000/api/v1/conversations | jq -r '.conversation_id')

# 2. Send messages
curl -X POST http://localhost:8000/api/v1/conversations/$CONV_ID/messages \
  -H "Content-Type: application/json" \
  -d '{"message": "I eat 3 meals a day"}'

curl -X POST http://localhost:8000/api/v1/conversations/$CONV_ID/messages \
  -H "Content-Type: application/json" \
  -d '{"message": "Breakfast is eggs and bread"}'

# ... continue until is_complete=true

# 3. Get final scores
curl http://localhost:8000/api/v1/conversations/$CONV_ID/score
```

### List Recent Conversations

```bash
curl "http://localhost:8000/api/v1/conversations?limit=10"
```

### Delete Old Conversations

```bash
# Get completed conversations
CONVS=$(curl "http://localhost:8000/api/v1/conversations?status=completed" | jq -r '.[].id')

# Delete each one
for id in $CONVS; do
    curl -X DELETE "http://localhost:8000/api/v1/conversations/$id"
done
```

---

**Version:** 1.0.0  
**Last Updated:** 2024
