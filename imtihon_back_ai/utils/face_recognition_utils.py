# face_recognition_utils.py
import cv2
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
import face_recognition
from typing import Optional, Tuple


class FaceRecognitionUtils:
    """Utility class for face recognition operations"""

    EMBEDDING_DIM = 128

    @staticmethod
    def extract_face_embedding(image_data: bytes) -> Optional[np.ndarray]:
        """
        Extract face embedding from image bytes.

        Returns a 128-dimensional face encoding (dtype=float32) or None if no face found.
        """
        try:
            # Decode image from bytes
            npimg = np.frombuffer(image_data, np.uint8)
            image = cv2.imdecode(npimg, cv2.IMREAD_COLOR)

            if image is None:
                return None

            # Convert BGR to RGB (face_recognition expects RGB)
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)

            # Find face locations
            face_locations = face_recognition.face_locations(rgb_image)

            if not face_locations:
                return None

            # Extract face encodings (use first face if multiple found)
            face_encodings = face_recognition.face_encodings(rgb_image, face_locations)

            if not face_encodings:
                return None

            # IMPORTANT:
            # face_recognition encodings are 128-D. Padding them with zeros to 512-D will
            # artificially inflate cosine similarity (most dimensions are identical zeros).
            encoding_128d = np.asarray(face_encodings[0], dtype=np.float32)

            if encoding_128d.shape[0] != FaceRecognitionUtils.EMBEDDING_DIM:
                return None

            return encoding_128d

        except Exception as e:
            print(f"Error extracting face embedding: {e}")
            return None

    @staticmethod
    def _l2_normalize(vec: np.ndarray, eps: float = 1e-12) -> Optional[np.ndarray]:
        vec = np.asarray(vec, dtype=np.float32).reshape(-1)
        norm = float(np.linalg.norm(vec))
        if not np.isfinite(norm) or norm < eps:
            return None
        return vec / norm

    @staticmethod
    def compare_faces(
        embedding1: np.ndarray, embedding2: np.ndarray, threshold: float = 0.6
    ) -> Tuple[bool, float]:
        """
        Compare two face embeddings using cosine similarity.

        Returns (is_match, similarity_score).
        """
        try:
            e1 = FaceRecognitionUtils._l2_normalize(embedding1)
            e2 = FaceRecognitionUtils._l2_normalize(embedding2)

            if e1 is None or e2 is None:
                return False, 0.0

            # Dimension guard (prevents comparing 128-D vs 512-D data)
            if e1.shape[0] != e2.shape[0]:
                return False, 0.0

            similarity = float(cosine_similarity(e1.reshape(1, -1), e2.reshape(1, -1))[0][0])
            is_match = similarity >= threshold
            return is_match, similarity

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
