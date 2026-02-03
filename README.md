# AI PBX Voice Backend

<div align="center">

![Python](https://img.shields.io/badge/python-3.10+-blue.svg)
![FastAPI](https://img.shields.io/badge/FastAPI-0.109+-green.svg)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0+-orange.svg)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-13+-blue.svg)
![License](https://img.shields.io/badge/license-MIT-green.svg)
![Tests](https://img.shields.io/badge/tests-passing-brightgreen.svg)

**A production-grade, fully asynchronous backend service for AI-powered voice processing**

[Features](#-key-features) • [Quick Start](#-quick-start) • [Architecture](#-architecture) • [API Docs](#-api-endpoints) • [Testing](#-testing)

</div>

---

## 📋 Overview

A real-world implementation of an AI-powered PBX voice processing pipeline that demonstrates production-grade async backend patterns. The system ingests real-time audio metadata streams, guarantees race-safe packet storage under heavy concurrency, and performs AI transcription and sentiment analysis with intelligent retry logic.

**This project focuses on correctness, concurrency safety, and resilience** - not just functionality.

### 🎯 Core Objectives

- ✅ Safely ingest real-time audio packets at scale
- ✅ Guarantee idempotent and race-free writes
- ✅ Handle out-of-order and duplicate packets gracefully
- ✅ Decouple ingestion from AI processing
- ✅ Survive unreliable external AI dependencies
- ✅ Demonstrate production-ready async backend patterns

---

## 🚀 Key Features

### Audio Ingestion
- **Asynchronous ingestion** of audio metadata packets
- **Sequence-based ordering** validation
- **Non-blocking** request handling
- **Duplicate protection** using database constraints
- **Missing packet detection** with logging (no request failure)

### Concurrency & Race Safety
- **Row-level locking** using `SELECT ... FOR UPDATE`
- **Idempotent call creation** under concurrent requests
- **Unique constraints** to prevent duplicate packets
- **Safe concurrent inserts** with proper error handling
- **Verified via async race condition tests**

### Call Lifecycle Management
- **Explicit state transitions** through defined lifecycle
- **End-of-stream detection** using sentinel packet
- **Guaranteed single AI processing** execution per call

### AI Processing Pipeline
- **Background processing** using FastAPI background tasks
- **Unreliable service simulation** (25% random failure rate)
- **Exponential backoff retry** logic (1s → 2s → 4s → 8s)
- **Automatic failure recovery** and state handling
- **Persistent result storage**

### Testing & Reliability
- **Async test suite** using pytest
- **Concurrency simulation** for packet ingestion
- **Database state validation** after race conditions
- **15+ comprehensive test cases**

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────┐
│                    Client Layer                          │
│   (Audio streaming clients, mobile apps, web apps)      │
└─────────────────────────────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────┐
│                   API Layer (FastAPI)                    │
│  • Request validation (Pydantic)                         │
│  • Race-safe packet ingestion                            │
│  • Background task orchestration                         │
└─────────────────────────────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────┐
│           Database Layer (PostgreSQL + asyncpg)          │
│  • Row-level locking (SELECT FOR UPDATE)                │
│  • Unique constraints (call_id, sequence)                │
│  • ACID transactions                                     │
└─────────────────────────────────────────────────────────┘
                          ▼
┌─────────────────────────────────────────────────────────┐
│              Background Workers                          │
│  • AI transcription processing                           │
│  • Retry with exponential backoff                        │
│  • State machine management                              │
└─────────────────────────────────────────────────────────┘
```

### Call Lifecycle States

```
   [Created]
       ↓
  IN_PROGRESS ────┐
       ↓          │
   COMPLETED      │ (more packets rejected)
       ↓          │
 PROCESSING_AI    │
    ↙     ↘      │
ARCHIVED  FAILED  │
                  │
  (new packets)   │
      └───────────┘
```

---

## 📁 Project Structure

```
app/
├── api/
│   └── call.py              # Audio ingestion endpoints
├── db/
│   ├── models.py            # SQLAlchemy async models
│   ├── enums.py             # Call and AI state enums
│   └── session.py           # Async DB session management
├── services/
│   ├── ai_mock.py           # Unreliable AI service simulation
│   └── retry.py             # Exponential backoff retry logic
├── workers/
│   └── ai_processor.py      # Background AI processing worker
├── tests/
│   ├── conftest.py          # Async DB and app fixtures
│   ├── test_race.py         # Concurrency and race tests
│   └── test_api.py          # API endpoint tests
└── main.py                  # FastAPI application entry point
```

---

## 🛠️ Quick Start

### Prerequisites

- Python 3.10 or higher
- PostgreSQL 13+
- Virtual environment (recommended)

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/ai-pbx-voice-backend.git
cd ai-pbx-voice-backend

# Create virtual environment
python -m venv venv
source venv/bin/activate  # Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt

# Setup database
createdb ai_pbx
createdb ai_pbx_test

# Configure environment
cp .env.example .env
# Edit .env with your database credentials
```

### Configuration

Create a `.env` file:

```env
DATABASE_URL=postgresql+asyncpg://postgres:postgres@localhost:5432/ai_pbx
AI_SERVICE_FAILURE_RATE=0.25
AI_SERVICE_BASE_DELAY=0.5
MAX_RETRIES=4
```

### Run the Server

```bash
uvicorn app.main:app --reload
```

The API will be available at `http://localhost:8000`

- **Swagger UI:** http://localhost:8000/docs
- **ReDoc:** http://localhost:8000/redoc

---

## 🐳 Docker Setup

```bash
# Start services
docker-compose up --build

# Run in background
docker-compose up -d

# View logs
docker-compose logs -f app

# Stop services
docker-compose down
```

---

## 📡 API Endpoints

### Health Check

```http
GET /health
```

**Response:**
```json
{
  "status": "healthy"
}
```

### Ingest Audio Packet

```http
POST /api/v1/calls/ingest
Content-Type: application/json
```

**Request Body:**
```json
{
  "call_id": "call-123",
  "sequence": 0,
  "audio_data": "base64_encoded_audio",
  "duration_ms": 100,
  "is_final": false
}
```

**Response:**
```json
{
  "call_id": "call-123",
  "sequence": 0,
  "status": "accepted",
  "message": "Packet 0 stored successfully"
}
```

### Get Call Status

```http
GET /api/v1/calls/{call_id}/status
```

**Response:**
```json
{
  "call_id": "call-123",
  "state": "IN_PROGRESS",
  "last_sequence": 5,
  "total_packets": 6,
  "has_ai_result": false
}
```

---

## 💻 Usage Example

### Python Client

```python
import httpx
import asyncio

async def stream_audio():
    async with httpx.AsyncClient() as client:
        call_id = "demo-call-001"
        
        # Send audio packets
        for i in range(10):
            response = await client.post(
                "http://localhost:8000/api/v1/calls/ingest",
                json={
                    "call_id": call_id,
                    "sequence": i,
                    "audio_data": f"audio_chunk_{i}",
                    "duration_ms": 100,
                    "is_final": i == 9  # Last packet
                }
            )
            print(f"Packet {i}: {response.json()}")
        
        # Wait for AI processing
        await asyncio.sleep(3)
        
        # Check status
        status = await client.get(
            f"http://localhost:8000/api/v1/calls/{call_id}/status"
        )
        print(f"Final status: {status.json()}")

asyncio.run(stream_audio())
```

### cURL

```bash
# Send packet
curl -X POST http://localhost:8000/api/v1/calls/ingest \
  -H "Content-Type: application/json" \
  -d '{
    "call_id": "test-001",
    "sequence": 0,
    "audio_data": "YXVkaW9fZGF0YQ==",
    "duration_ms": 100,
    "is_final": false
  }'

# Check status
curl http://localhost:8000/api/v1/calls/test-001/status
```

---

## 🧪 Testing

### Run All Tests

```bash
pytest
```

### Run with Verbose Output

```bash
pytest -v
```

### Run Specific Test File

```bash
pytest app/tests/test_race.py -v
```

### Run with Coverage

```bash
pytest --cov=app --cov-report=html
```

### Test Categories

- **Race Condition Tests** - Validates concurrent safety
- **API Integration Tests** - Tests endpoint behavior
- **Duplicate Handling Tests** - Verifies idempotency
- **Out-of-Order Tests** - Validates packet ordering logic

---

## 🔒 Concurrency & Race Safety

### Problem: Concurrent Call Creation

Two simultaneous requests for the same call could create duplicates:

```python
Request A: INSERT call_id='123'
Request B: INSERT call_id='123'  # Race condition!
```

### Solution: Row-Level Locking + Idempotent Handling

```python
async def _get_or_create_call_safe(db: AsyncSession, call_id: str) -> Call:
    # Lock the row to prevent concurrent creation
    result = await db.execute(
        select(Call).where(Call.id == call_id).with_for_update()
    )
    call = result.scalar_one_or_none()
    
    if call:
        return call
    
    try:
        call = Call(id=call_id, state=CallState.IN_PROGRESS)
        db.add(call)
        await db.flush()
        return call
    except IntegrityError:
        # Another transaction created it - fetch and return
        await db.rollback()
        result = await db.execute(
            select(Call).where(Call.id == call_id).with_for_update()
        )
        return result.scalar_one()
```

### Database Constraints

```sql
-- Prevent duplicate packets
CREATE UNIQUE INDEX uq_call_sequence ON audio_packets(call_id, sequence);
```

---

## 🤖 AI Processing & Retry Strategy

### Failure Model

- **25% random failure rate** (simulates real-world instability)
- **Variable latency** (0.5-2.0 seconds)
- **HTTP 503 errors** trigger retries

### Retry Policy

```
Attempt 1: Immediate (0s delay)
Attempt 2: Wait 1s
Attempt 3: Wait 2s
Attempt 4: Wait 4s
Attempt 5: Wait 8s
─────────────────────
Total max: 15 seconds
```

### Implementation

```python
async def retry_with_exponential_backoff(
    func: Callable,
    max_retries: int = 4,
    base_delay: float = 1.0,
    *args, **kwargs
) -> tuple[bool, Any]:
    for attempt in range(max_retries + 1):
        try:
            result = await func(*args, **kwargs)
            return True, result
        except Exception as e:
            if attempt < max_retries:
                delay = base_delay * (2 ** attempt)
                await asyncio.sleep(delay)
            else:
                return False, e
```

---

## 📊 Database Schema

### Call Table

| Column | Type | Description |
|--------|------|-------------|
| id | VARCHAR(255) | Primary key, unique call ID |
| state | ENUM | Current lifecycle state |
| last_sequence | INTEGER | Highest packet sequence received |
| created_at | TIMESTAMP | Call creation time |
| updated_at | TIMESTAMP | Last modification time |
| completed_at | TIMESTAMP | Call completion time |

### AudioPacket Table

| Column | Type | Description |
|--------|------|-------------|
| id | SERIAL | Auto-increment primary key |
| call_id | VARCHAR(255) | Foreign key to calls |
| sequence | INTEGER | Packet sequence number |
| audio_data | TEXT | Base64 audio or metadata |
| timestamp | TIMESTAMP | Packet ingestion time |
| duration_ms | INTEGER | Packet duration |

**Unique Constraint:** `(call_id, sequence)` prevents duplicates

### AIResult Table

| Column | Type | Description |
|--------|------|-------------|
| id | SERIAL | Auto-increment primary key |
| call_id | VARCHAR(255) | Foreign key to calls (unique) |
| transcript | TEXT | AI transcription result |
| sentiment | VARCHAR(50) | Sentiment analysis result |
| confidence | FLOAT | Confidence score |
| status | ENUM | Processing status |
| retry_count | INTEGER | Number of retry attempts |
| error_message | TEXT | Error details if failed |

---

## 🎯 Why This Project Stands Out

This project demonstrates **how real production backends are built**, not just how APIs work.

### Key Learnings

✅ **Correct Async Programming** with FastAPI  
✅ **Database-Level Race Condition Prevention**  
✅ **Idempotent Request Handling**  
✅ **Background Job Orchestration**  
✅ **Resilient External Service Integration**  
✅ **Strong Test-Driven Validation**

### Relevant For

- 🎯 Backend Engineering roles
- 🎯 Distributed Systems positions
- 🎯 Real-Time Data Pipeline projects
- 🎯 AI Service Integration work

---

## 📈 Performance Characteristics

- **Concurrent Requests:** Handles 100+ simultaneous requests per call
- **Duplicate Detection:** O(1) via database constraints
- **Packet Ordering:** Non-blocking, accepts out-of-order packets
- **AI Processing:** Async background processing
- **Retry Strategy:** Max 15 seconds with exponential backoff

---

## 🛡️ Production Considerations

### Implemented

✅ Comprehensive error handling  
✅ Structured logging  
✅ Health check endpoints  
✅ Database connection pooling  
✅ Input validation (Pydantic)  
✅ SQL injection prevention (ORM)  
✅ CORS configuration  
✅ Docker containerization

### For Production Deployment

- [ ] Authentication/Authorization (JWT, API keys)
- [ ] Rate limiting (per IP, per user)
- [ ] Distributed task queue (Celery + Redis)
- [ ] Caching layer (Redis)
- [ ] Monitoring (Prometheus/Grafana)
- [ ] Log aggregation (ELK Stack)
- [ ] Load balancing (Nginx/HAProxy)
- [ ] SSL/TLS certificates

---

## 🔧 Technology Stack

| Component | Technology |
|-----------|-----------|
| Framework | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy 2.0 (async) |
| Driver | asyncpg |
| Validation | Pydantic v2 |
| Testing | pytest + pytest-asyncio |
| Containerization | Docker + Docker Compose |

---

## 📝 Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `DATABASE_URL` | PostgreSQL connection string | Required |
| `AI_SERVICE_FAILURE_RATE` | AI service failure rate (0.0-1.0) | 0.25 |
| `AI_SERVICE_BASE_DELAY` | Base processing delay (seconds) | 0.5 |
| `MAX_RETRIES` | Maximum retry attempts | 4 |

---

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

1. Fork the repository
2. Create your feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

---

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- Built with [FastAPI](https://fastapi.tiangolo.com/)
- Database ORM by [SQLAlchemy](https://www.sqlalchemy.org/)
- Async PostgreSQL driver [asyncpg](https://github.com/MagicStack/asyncpg)

---

## 📧 Contact

For questions or feedback, please open an issue on GitHub.

---

<div align="center">

**Built with ❤️ to demonstrate production-grade async Python backend development**

⭐ Star this repo if you find it helpful!

</div>