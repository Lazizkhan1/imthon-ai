"""
Student faces database models
"""

from sqlalchemy import Column, Integer, String
from pgvector.sqlalchemy import Vector

from config.database import Base


class StudentFaces(Base):
    __tablename__ = "student_faces"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(String, unique=True, index=True)
    # face_recognition produces 128-D embeddings
    embedding = Column(Vector(128), nullable=False)

    def __repr__(self):
        return f"<StudentFaces(student_id='{self.student_id}', embedding_dim=128)>"
