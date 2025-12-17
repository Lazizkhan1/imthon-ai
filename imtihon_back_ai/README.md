# Imtihon Back AI - Real-time Exam Monitoring System

## Overview

Imtihon Back AI is a FastAPI-based microservice designed for real-time exam monitoring and student verification using computer vision and AI technologies. The system performs live face recognition, object detection, liveness detection, and behavioral monitoring to ensure exam integrity.

## Key Features

- **Real-time Face Recognition**: Verify student identity using face embeddings (512-dimensional vectors)
- **Liveness Detection**: Detect fake/spoofed faces using MediaPipe face mesh analysis
- **Object Detection**: Identify unauthorized objects (phones, books) using YOLOv8
- **Multi-person Detection**: Alert when multiple people appear in the exam frame
- **WebSocket Communication**: Real-time bidirectional communication for video stream processing
- **GPU Acceleration**: CUDA-enabled PyTorch for high-performance inference
- **Asynchronous Processing**: Celery for background task execution (evidence reporting)
- **PostgreSQL Integration**: Store and retrieve student face embeddings

## Technology Stack

### Core Framework
- **FastAPI 0.116.1** - Modern async web framework
- **Python 3.12** - Programming language
- **Uvicorn/Gunicorn** - ASGI server

### AI/ML Libraries
- **YOLOv8 (Ultralytics)** - Real-time object detection
- **MediaPipe 0.10.21** - Face mesh and landmark detection
- **OpenCV 4.9.0.80** - Computer vision operations
- **face_recognition** - Face encoding and comparison
- **PyTorch (CUDA 12.6)** - GPU-accelerated deep learning

### Database
- **PostgreSQL** - Primary database with pgvector extension
- **SQLAlchemy (Async)** - ORM with async support
- **asyncpg** - Async PostgreSQL driver

### Task Queue
- **Celery 5.5.3** - Distributed task queue
- **Redis** - Message broker for Celery

### Other Key Dependencies
- **NumPy 1.26.4** - Numerical computing
- **Pandas 2.3.1** - Data manipulation
- **scikit-learn** - Machine learning utilities (cosine similarity)
- **httpx** - Async HTTP client

## System Architecture

```
┌─────────────────┐
│   WebSocket     │
│   Connection    │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────┐
│   FastAPI Application           │
│   - WebSocket Handler           │
│   - Face Verification           │
│   - YOLO Object Detection       │
│   - Liveness Detection          │
└────────┬───────────────┬────────┘
         │               │
         ▼               ▼
┌──────────────┐  ┌─────────────┐
│  PostgreSQL  │  │   Celery    │
│  (Faces DB)  │  │   Workers   │
└──────────────┘  └──────┬──────┘
                         │
                         ▼
                  ┌─────────────┐
                  │    Redis    │
                  │   (Broker)  │
                  └─────────────┘
```

## Directory Structure

```
imtihon_back_ai/
├── main.py                          # FastAPI application entry point
├── requirements.txt                 # Python dependencies
├── Dockerfile                       # Container configuration
├── alembic.ini                      # Database migration config
├── yolov8n.pt                       # YOLOv8 model weights
│
├── routes/
│   ├── websocket_main.py           # Main WebSocket endpoint
│   ├── websocket.py                # Alternative WebSocket implementations
│   └── websocket2.py
│
├── models/
│   └── yolo_model.py               # YOLO model initialization
│
├── utils/
│   ├── face_recognition_utils.py   # Face recognition utilities
│   └── verify_user_token.py        # Token verification
│
├── config/
│   └── database.py                 # Database configuration
│
├── db/
│   └── student_faces.py            # Student face model
│
├── celery_config/
│   ├── celery_worker.py            # Celery configuration
│   └── tasks.py                    # Background tasks
│
└── alembic/
    └── versions/                    # Database migrations
```

## Installation

### Prerequisites

- Python 3.12+
- PostgreSQL with pgvector extension
- Redis server
- NVIDIA GPU (optional, for CUDA acceleration)
- Docker & Docker Compose (for containerized deployment)

### Local Development Setup

1. **Clone the repository**
```bash
cd imtihon_back_ai
```

2. **Create virtual environment**
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

3. **Install dependencies**
```bash
pip install -r requirements.txt
```

4. **Configure environment variables**
Create a `.env` file:
```env
DB_HOST=localhost
DB_PORT=5432
DB_NAME=imtihon_db
DB_USER=postgres
DB_PASSWORD=your_password

CELERY_BROKER_URL=redis://localhost:6379/0
CELERY_RESULT_BACKEND=redis://localhost:6379/0
```

5. **Run database migrations**
```bash
alembic upgrade head
```

6. **Start Redis server**
```bash
redis-server
```

7. **Start Celery worker** (in separate terminal)
```bash
celery -A celery_config.tasks worker --loglevel=info
```

8. **Start FastAPI application**
```bash
uvicorn main:app --reload --host 0.0.0.0 --port 8001
```

### Docker Deployment

Build and run with Docker Compose (from project root):
```bash
docker-compose up --build
```

The service will be available at `http://localhost:8001`

## API Endpoints

### REST Endpoints

#### Health Check
```http
GET /health
```
Returns service health status.

**Response:**
```json
{
  "status": "healthy",
  "service": "FastAPI AI Service"
}
```

#### Home Page
```http
GET /
```
Returns HTML test interface for WebSocket connection.

### WebSocket Endpoints

#### Main Monitoring WebSocket
```
WS /ws/monitor?student_id={student_id}&session_id={session_id}&token={jwt_token}
```

**Query Parameters:**
- `student_id` (required): Student unique identifier
- `session_id` (required): Exam session identifier
- `token` (optional): JWT authentication token

**Message Format (Client → Server):**
```json
{
  "type": "frame",
  "data": "base64_encoded_image"
}
```

**Message Formats (Server → Client):**

1. **Face Verification Result:**
```json
{
  "status": "verified",
  "message": "Face verified successfully",
  "similarity": 0.85
}
```

2. **YOLO Detection:**
```json
{
  "type": "yolo",
  "data": "base64_encoded_annotated_image",
  "detections": {
    "person": 2,
    "cell phone": 1
  }
}
```

3. **Liveness Detection:**
```json
{
  "type": "liveness",
  "is_live": true,
  "ear": 0.25,
  "head_movement": 8.5
}
```

4. **Warning Messages:**
```json
{
  "type": "warning",
  "message": "Multiple people detected"
}
```

## Core Features Explained

### 1. Face Verification

The system verifies student identity at the start of each session:

- Extracts 512-dimensional face embedding from live video
- Compares with stored embedding using cosine similarity
- Threshold: 0.6 (configurable via `FACE_VERIFICATION_THRESHOLD`)
- Maximum 3 verification attempts

**Implementation:** `utils/face_recognition_utils.py`

### 2. Object Detection (YOLO)

Monitors for unauthorized objects during exams:

- **Target Classes:** person, cell phone, book
- **Model:** YOLOv8n (nano) for fast inference
- **Alerts:** Triggered when phones or extra people detected
- **GPU Accelerated:** Automatic CUDA detection

**Configuration:** `models/yolo_model.py`

### 3. Liveness Detection

Prevents spoofing with pre-recorded videos or photos:

- **Eye Aspect Ratio (EAR):** Detects blinking (threshold: 0.2)
- **Head Movement:** Tracks nose position changes (threshold: 15px)
- **MediaPipe Face Mesh:** 468 facial landmarks
- **Automatic Alerts:** Non-live detection triggers Celery task

**Algorithm:** `routes/websocket_main.py`

### 4. Celery Background Tasks

Asynchronous evidence submission to CRUD service:

**Tasks:**
- `send_evidence`: Upload detection images with metadata
- `send_liveness`: Report liveness check failures

**Configuration:** `celery_config/tasks.py`

## Configuration

### YOLO Settings
```python
# routes/websocket_main.py
TARGET_CLASSES = {"person", "cell phone", "book"}
```

### Face Recognition Thresholds
```python
FACE_VERIFICATION_THRESHOLD = 0.6
MAX_VERIFICATION_ATTEMPTS = 3
```

### Liveness Detection Thresholds
```python
EAR_THRESHOLD = 0.2           # Eye aspect ratio
HEAD_MOVEMENT_THRESHOLD = 15   # Pixels
```

### GPU Configuration
The system automatically detects and uses NVIDIA GPUs:
```python
# Automatic GPU detection on startup
check_gpu_status()
```

## Database Models

### StudentFaces Table
```python
class StudentFaces(Base):
    __tablename__ = "student_faces"
    
    id: int (Primary Key)
    student_id: str (Unique)
    face_embedding: Vector(512)  # pgvector
    created_at: datetime
    updated_at: datetime
```

## Performance Optimization

### GPU Acceleration
- PyTorch with CUDA 12.6 support
- YOLOv8 model runs on GPU automatically
- Memory optimization for batch processing

### Async Operations
- Async database queries with SQLAlchemy
- Non-blocking WebSocket communication
- Concurrent video frame processing

### Docker Optimization
- Multi-stage builds for smaller images
- CUDA toolkit pre-installed
- Layer caching for faster rebuilds

## Monitoring and Logging

### GPU Status Logging
```
Number of GPUs available: 1
GPU 0: NVIDIA GeForce RTX 3080 - Total Memory: 10.00 GB
```

### WebSocket Events
- Connection established/closed
- Frame processing time
- Detection results
- Error messages

### Celery Task Logging
- Task received confirmation
- API request status
- Evidence submission results

## API Integration

### CRUD Service Communication

The AI service sends evidence to the Django CRUD service:

**Endpoint:** `http://django:8000/imtihon/crud/api/students/evidence/`

**Authentication:** API Key in headers
```python
"X-API-KEY": "52953885efcce046770bc5c576bab385763641cfb9c9ae1b8509111394106998"
```

**Payload:**
- Image file (JPEG)
- Session ID
- Detection type (device/multiple_people)

## Security Considerations

1. **Token Verification:** JWT tokens for WebSocket authentication
2. **API Key:** Secure key for inter-service communication
3. **CORS Configuration:** Wildcard in development, restricted in production
4. **Database Security:** Async connections with connection pooling
5. **Environment Variables:** Sensitive data in `.env` file

## Troubleshooting

### Common Issues

**1. GPU Not Detected**
```bash
# Check NVIDIA driver
nvidia-smi

# Verify PyTorch CUDA
python -c "import torch; print(torch.cuda.is_available())"
```

**2. WebSocket Connection Failed**
- Verify student exists in database
- Check token validity
- Ensure session_id is valid

**3. Celery Tasks Not Running**
```bash
# Check Redis connection
redis-cli ping

# Verify Celery worker
celery -A celery_config.tasks inspect active
```

**4. Face Recognition Errors**
- Ensure proper lighting in video
- Check camera resolution
- Verify face embedding exists in database

## Development

### Running Tests
```bash
pytest tests/
```

### Code Style
```bash
# Format code
black .

# Lint code
flake8 .
```

### Database Migrations
```bash
# Create migration
alembic revision --autogenerate -m "description"

# Apply migration
alembic upgrade head

# Rollback
alembic downgrade -1
```

