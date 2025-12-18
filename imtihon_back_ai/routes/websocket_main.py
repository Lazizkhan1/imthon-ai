from fastapi import APIRouter, WebSocket, Query, WebSocketDisconnect, Depends
import numpy as np
import cv2
from models.yolo_model import model, COCO_CLASSES
from celery_config.tasks import send_evidence, send_liveness
from db.student_faces import StudentFaces
from utils.face_recognition_utils import FaceRecognitionUtils
from config.database import AsyncSessionLocal, get_db
from sqlalchemy.orm import Session
import mediapipe as mp
import json
import torch  # Add torch import for GPU detection

# Add required imports at the top of your main file
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from config.database import AsyncSessionLocal  # Make sure this import is correct
import httpx


def check_gpu_status():
    """Check and print GPU status"""
    if torch.cuda.is_available():
        gpu_count = torch.cuda.device_count()
        print(f"Number of GPUs available: {gpu_count}")

        for i in range(gpu_count):
            gpu_name = torch.cuda.get_device_name(i)
            memory_total = torch.cuda.get_device_properties(i).total_memory / 1e9  # GB
            print(f"GPU {i}: {gpu_name} - Total Memory: {memory_total:.2f} GB")
    else:
        print("No GPUs available, using CPU")


# Call this at application startup
check_gpu_status()


router = APIRouter()

# YOLO target classes
TARGET_CLASSES = {"person", "cell phone", "book"}

# Mediapipe FaceMesh setup
mp_face_mesh = mp.solutions.face_mesh
face_mesh = mp_face_mesh.FaceMesh(static_image_mode=False, max_num_faces=1)

# Landmark indices for liveness detection
LEFT_EYE_IDXS = [362, 385, 387, 263, 373, 380]
RIGHT_EYE_IDXS = [33, 160, 158, 133, 153, 144]
NOSE_IDX = 1

# Liveness detection thresholds
EAR_THRESHOLD = 0.2
HEAD_MOVEMENT_THRESHOLD = 15

# Face verification settings
FACE_VERIFICATION_THRESHOLD = 0.6
MAX_VERIFICATION_ATTEMPTS = 3


def compute_ear(pts):
    A = np.linalg.norm(np.array(pts[1]) - np.array(pts[5]))
    B = np.linalg.norm(np.array(pts[2]) - np.array(pts[4]))
    C = np.linalg.norm(np.array(pts[0]) - np.array(pts[3]))
    return (A + B) / (2.0 * C)


def get_landmark_points(landmarks, indices, w, h):
    return [
        (int(landmarks.landmark[i].x * w), int(landmarks.landmark[i].y * h))
        for i in indices
    ]


sent_evidence_sessions = set()
sent_liveness_sessions = set()


async def verify_student_face(
    websocket: WebSocket, student_id: str, db: AsyncSession
) -> bool:
    """
    Verify student's face during WebSocket connection
    Returns True if verification successful, False otherwise
    """
    try:
        # Fix: Use async query methods
        result = await db.execute(
            select(StudentFaces).where(StudentFaces.student_id == student_id)
        )
        student = result.scalar_one_or_none()

        if not student:
            await websocket.send_text(
                json.dumps(
                    {"status": "error", "message": "Student not found in database"}
                )
            )
            return False

        # Convert stored embedding to numpy array
        stored_embedding = np.array(student.embedding)
        verification_attempts = 0

        # Send verification instruction to client
        await websocket.send_text(
            json.dumps(
                {
                    "status": "verification_required",
                    "message": "Please look at the camera for face verification",
                }
            )
        )

        while verification_attempts < MAX_VERIFICATION_ATTEMPTS:
            try:
                # Receive frame data
                data = await websocket.receive_bytes()
                npimg = np.frombuffer(data, np.uint8)
                frame = cv2.imdecode(npimg, cv2.IMREAD_COLOR)

                # Check if face is present in frame
                if not FaceRecognitionUtils.detect_face_in_frame(frame):
                    await websocket.send_text(
                        json.dumps(
                            {
                                "status": "verification_in_progress",
                                "message": "No face detected. Please position your face in the camera.",
                            }
                        )
                    )
                    verification_attempts += 1
                    continue

                # Encode frame back to bytes for embedding extraction
                _, buffer = cv2.imencode(".jpg", frame)
                frame_bytes = buffer.tobytes()

                # Extract embedding from current frame
                current_embedding = FaceRecognitionUtils.extract_face_embedding(
                    frame_bytes
                )

                if current_embedding is None:
                    await websocket.send_text(
                        json.dumps(
                            {
                                "status": "verification_in_progress",
                                "message": "Could not extract face features. Please ensure good lighting.",
                            }
                        )
                    )
                    verification_attempts += 1
                    continue

                # Compare embeddings
                is_match, similarity_score = FaceRecognitionUtils.compare_faces(
                    stored_embedding, current_embedding, FACE_VERIFICATION_THRESHOLD
                )

                if is_match:
                    await websocket.send_text(
                        json.dumps(
                            {
                                "status": "verification_success",
                                "message": f"Face verification successful! Similarity: {similarity_score:.3f}",
                            }
                        )
                    )
                    return True
                else:
                    verification_attempts += 1
                    remaining_attempts = (
                        MAX_VERIFICATION_ATTEMPTS - verification_attempts
                    )

                    if remaining_attempts > 0:
                        await websocket.send_text(
                            json.dumps(
                                {
                                    "status": "verification_in_progress",
                                    "message": f"Face verification failed. Similarity: {similarity_score:.3f}. {remaining_attempts} attempts remaining.",
                                }
                            )
                        )
                    else:
                        await websocket.send_text(
                            json.dumps(
                                {
                                    "status": "verification_failed",
                                    "message": "Face verification failed after maximum attempts. Connection will be closed.",
                                }
                            )
                        )
                        return False

            except WebSocketDisconnect:
                return False
            except Exception as e:
                print(f"Error during verification: {e}")
                verification_attempts += 1

        return False

    except Exception as e:
        print(f"Error in face verification: {e}")
        await websocket.send_text(
            json.dumps({"status": "error", "message": "Verification process failed"})
        )
        return False


@router.websocket("/ws")
async def websocket_endpoint(
    websocket: WebSocket, session_id: str = Query(...), student_id: str = Query(...)
):
    await websocket.accept()

    # Fix: Get database session manually for WebSocket
    async with AsyncSessionLocal() as db:
        try:
            # Perform face verification first
            verification_success = await verify_student_face(websocket, student_id, db)

            if not verification_success:
                await websocket.close(code=1008, reason="Face verification failed")
                return

            # Send success message and start monitoring
            await websocket.send_text(
                json.dumps(
                    {
                        "status": "monitoring_started",
                        "message": "Face verification successful. Exam monitoring started.",
                    }
                )
            )
            # Initialize monitoring variables
            eyes_were_closed = False
            head_moved = False
            is_alive = False
            prev_nose_pos = None

            # Check GPU availability and set device for multiple GPUs
            if torch.cuda.is_available():
                gpu_count = torch.cuda.device_count()
                # Use GPU based on session_id hash for load balancing
                gpu_id = hash(session_id) % gpu_count
                device = f"cuda:{gpu_id}"
                print(
                    f"Using GPU {gpu_id} for session {session_id} (Total GPUs: {gpu_count})"
                )
            else:
                device = "cpu"
                print("Using device: CPU")

            # Main monitoring loop
            while True:
                data = await websocket.receive_bytes()
                npimg = np.frombuffer(data, np.uint8)
                frame = cv2.imdecode(npimg, cv2.IMREAD_COLOR)
                h, w, _ = frame.shape

                # ----------------- LIVENESS DETECTION -----------------
                rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
                results = face_mesh.process(rgb)
                if results.multi_face_landmarks:
                    face_landmarks = results.multi_face_landmarks[0]
                    for idx in LEFT_EYE_IDXS + RIGHT_EYE_IDXS + [NOSE_IDX]:
                        landmark = face_landmarks.landmark[idx]
                        x = int(landmark.x * w)
                        y = int(landmark.y * h)
                        cv2.circle(frame, (x, y), 2, (0, 255, 255), -1)  # yellow dots

                    # Nose movement
                    nose = face_landmarks.landmark[NOSE_IDX]
                    nose_x, nose_y = int(nose.x * w), int(nose.y * h)
                    if prev_nose_pos:
                        dx = abs(nose_x - prev_nose_pos[0])
                        dy = abs(nose_y - prev_nose_pos[1])
                        if dx > HEAD_MOVEMENT_THRESHOLD or dy > HEAD_MOVEMENT_THRESHOLD:
                            head_moved = True
                    prev_nose_pos = (nose_x, nose_y)

                    # Eye Aspect Ratio (EAR)
                    left_eye_pts = get_landmark_points(
                        face_landmarks, LEFT_EYE_IDXS, w, h
                    )
                    right_eye_pts = get_landmark_points(
                        face_landmarks, RIGHT_EYE_IDXS, w, h
                    )

                    left_ear = compute_ear(left_eye_pts)
                    right_ear = compute_ear(right_eye_pts)
                    avg_ear = (left_ear + right_ear) / 2.0
                    eye_status = "Closed" if avg_ear < EAR_THRESHOLD else "Open"

                    if eye_status == "Closed":
                        eyes_were_closed = True
                    elif eyes_were_closed and eye_status == "Open" or head_moved:
                        is_alive = True

                # ----------------- YOLO OBJECT DETECTION -----------------
                # Use GPU for YOLO model inference
                results = model(
                    frame,
                    stream=True,
                    imgsz=384,
                    conf=0.5,
                    device=device,  # Use the assigned GPU
                )

                detections = []
                for result in results:
                    for box in result.boxes.cpu().numpy():
                        cls_id = int(box.cls[0])
                        class_name = COCO_CLASSES[cls_id]
                        conf = float(box.conf[0])
                        x1, y1, x2, y2 = map(int, box.xyxy[0])
                        if class_name in TARGET_CLASSES and conf > 0.5:
                            detections.append(
                                {
                                    "class": class_name,
                                    "conf": conf,
                                    "bbox": [x1, y1, x2, y2],
                                }
                            )
                            color = (
                                (0, 255, 0) if class_name == "person" else (255, 0, 0)
                            )
                            cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                            cv2.putText(
                                frame,
                                f"{class_name} {conf:.2f}",
                                (x1, y1 - 10),
                                cv2.FONT_HERSHEY_SIMPLEX,
                                0.7,
                                color,
                                2,
                            )

                # Rest of your code remains the same...
                # Highlight if violations occur
                person_count = sum(1 for d in detections if d["class"] == "person")
                phone_or_book = any(
                    d["class"] in ["cell phone", "book"] for d in detections
                )
                if person_count > 1 or phone_or_book:
                    overlay = frame.copy()
                    cv2.rectangle(overlay, (0, 0), (w, h), (0, 0, 255), -1)
                    cv2.addWeighted(overlay, 0.35, frame, 0.65, 0, frame)

                # Add liveness confirmation overlay
                if is_alive and session_id not in sent_liveness_sessions:
                    cv2.putText(
                        frame,
                        "Liveness Confirmed",
                        (20, 40),
                        cv2.FONT_HERSHEY_SIMPLEX,
                        1,
                        (0, 255, 0),
                        2,
                    )
                    send_liveness.delay(session_id, True)
                    sent_liveness_sessions.add(session_id)

                # Encode & send frame
                _, buffer = cv2.imencode(".jpg", frame)
                if (
                    person_count > 1 or phone_or_book
                ) and session_id not in sent_evidence_sessions:
                    send_evidence.delay(
                        person_count > 1, phone_or_book, buffer.tobytes(), session_id
                    )
                    sent_evidence_sessions.add(session_id)

                await websocket.send_bytes(buffer.tobytes())

        except WebSocketDisconnect:
            print(f"WebSocket disconnected for session {session_id}")
        except Exception as e:
            print(f"WebSocket error for session {session_id}: {e}")
        finally:
            await db.close()


# Add this to your existing router file or create a new one

from fastapi import APIRouter, File, UploadFile, HTTPException, Depends, Header
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from config.database import get_db  # Assuming you have this function
from db.student_faces import StudentFaces  # Your existing model
from utils.face_recognition_utils import FaceRecognitionUtils
import numpy as np

import httpx


@router.post("/student/register")
async def register_student_face(
    student_id: str,
    image: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    authorization: str = Header(None),
):
    """
    Register a student's face in the database
    """

    try:
        # if not authorization:
        #     raise HTTPException(status_code=401, detail="Authorization header missing")
        #
        # # Example: "Bearer <token>"
        # token = (
        #     authorization.split("Bearer ")[-1]
        #     if authorization.startswith("Bearer ")
        #     else authorization
        # )
        # async with httpx.AsyncClient() as client:
        #     result = await client.get(
        #         "http://django:8000/imtihon/crud/api/students/me/",
        #         headers={"Authorization": f"Bearer {token}"},
        #     )
        # if result.status_code != 200:
        #     raise HTTPException(
        #         status_code=result.status_code,
        #         detail=f"Failed to fetch student: {result.text}",
        #     )
        #
        # status_code = result.status_code
        # result = result.json()
        # student_id_result = result["student_id_number"]
        # if student_id_result != student_id:
        #     raise HTTPException(
        #         status_code=status_code,
        #         detail=f"You are not: {result['first_name']}",
        #     )

        # Validate file type
        if not image.content_type.startswith("image/"):
            raise HTTPException(status_code=400, detail="File must be an image")

        # Read image data
        image_data = await image.read()

        # Extract face embedding
        embedding = FaceRecognitionUtils.extract_face_embedding(image_data)

        if embedding is None:
            raise HTTPException(status_code=400, detail="No face detected in the image")

        # Check if student already exists using async query
        result = await db.execute(
            select(StudentFaces).where(StudentFaces.student_id == student_id)
        )
        existing_student = result.scalar_one_or_none()

        if existing_student:
            # Update existing student's face embedding
            existing_student.embedding = embedding.tolist()
            message = "Student face updated successfully"
        else:
            # Create new student face record
            new_student_face = StudentFaces(
                student_id=student_id, embedding=embedding.tolist()
            )
            db.add(new_student_face)
            message = "Student face registered successfully"
        # async with httpx.AsyncClient() as client:
        #     result = await client.post(
        #         "http://django:8000/imtihon/crud/api/students/verification/updae-face-verification/",
        #         headers={"Authorization": f"Bearer {token}"},
        #     )
        # if result.status_code != 200:
        #     raise HTTPException(
        #         status_code=result.status_code,
        #         detail=f"Failed to update verification of student: {result.text}",
        #     )

        await db.commit()
        return {"message": message, "student_id": student_id}

    except HTTPException:
        raise
    except Exception as e:
        await db.rollback()
        raise HTTPException(status_code=500, detail=f"Registration failed: {str(e)}")


@router.get("/student/{student_id}/verify")
async def get_student_for_verification(
    student_id: str, db: AsyncSession = Depends(get_db)
):
    """
    Get student data for verification (used internally)
    """
    result = await db.execute(
        select(StudentFaces).where(StudentFaces.student_id == student_id)
    )
    student = result.scalar_one_or_none()

    if not student:
        raise HTTPException(status_code=404, detail="Student not found")

    return {"student_id": student.student_id, "has_face_data": True}
