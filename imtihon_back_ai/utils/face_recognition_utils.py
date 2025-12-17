# face_recognition_utils.py
import cv2
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
import face_recognition
from typing import Optional, Tuple


class FaceRecognitionUtils:
    """Utility class for face recognition operations"""

    @staticmethod
    def extract_face_embedding(image_data: bytes) -> Optional[np.ndarray]:
        """
        Extract face embedding from image bytes
        Returns 128-dimensional face encoding or None if no face found
        """
        try:
            # Decode image from bytes
            npimg = np.frombuffer(image_data, np.uint8)
            image = cv2.imdecode(npimg, cv2.IMREAD_COLOR)

            # Convert BGR to RGB (face_recognition expects RGB)
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

            # Find face locations
            face_locations = face_recognition.face_locations(rgb_image)

            if not face_locations:
                return None

            # Extract face encodings (use first face if multiple found)
            face_encodings = face_recognition.face_encodings(rgb_image, face_locations)

            if face_encodings:
                # Convert to 512-dimensional vector to match your database
                encoding_128d = face_encodings[0]
                # Pad or extend to 512 dimensions (you can modify this based on your needs)
                encoding_512d = np.pad(encoding_128d, (0, 512 - 128), "constant")
                return encoding_512d

            return None

        except Exception as e:
            print(f"Error extracting face embedding: {e}")
            return None

    @staticmethod
    def compare_faces(
        embedding1: np.ndarray, embedding2: np.ndarray, threshold: float = 0.6
    ) -> Tuple[bool, float]:
        """
        Compare two face embeddings using cosine similarity
        Returns (is_match, similarity_score)
        """
        try:
            # Reshape embeddings for cosine similarity calculation
            emb1 = embedding1.reshape(1, -1)
            emb2 = embedding2.reshape(1, -1)

            # Calculate cosine similarity
            similarity = cosine_similarity(emb1, emb2)[0][0]

            # Check if similarity meets threshold
            is_match = similarity >= threshold

            return is_match, float(similarity)

        except Exception as e:
            print(f"Error comparing faces: {e}")
            return False, 0.0

    @staticmethod
    def detect_face_in_frame(frame: np.ndarray) -> bool:
        """
        Check if a face is present in the frame
        """
        try:
            rgb_frame = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            face_locations = face_recognition.face_locations(rgb_frame)
            return len(face_locations) > 0
        except Exception as e:
            print(f"Error detecting face: {e}")
            return False
