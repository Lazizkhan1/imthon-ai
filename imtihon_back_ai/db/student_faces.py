"""
Student faces database models
"""

from sqlalchemy import Column, Integer, String
from sqlalchemy.orm import declarative_base
from pgvector.sqlalchemy import Vector
import numpy as np

from config.database import Base


class StudentFaces(Base):
    __tablename__ = "student_faces"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(String, unique=True, index=True)
    embedding = Column(Vector(512), nullable=False)

    def __repr__(self):
        return f"<StudentFaces(student_id='{self.student_id}', embedding_dim=512)>"
