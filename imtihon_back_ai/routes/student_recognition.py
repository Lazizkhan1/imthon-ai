# # Add this to your existing router file or create a new one
#
# from fastapi import APIRouter, File, UploadFile, HTTPException, Depends
# from sqlalchemy.orm import Session
# from config.database import get_db  # Assuming you have this function
# from models.student_faces import StudentFaces  # Your existing model
# from face_recognition_utils import FaceRecognitionUtils
# import numpy as np
#
#
# # Add these endpoints to your existing router or create a new router
# @router.post("/student/register")
# async def register_student_face(
#     student_id: str, image: UploadFile = File(...), db: Session = Depends(get_db)
# ):
#     """
#     Register a student's face in the database
#     """
#     try:
#         # Validate file type
#         if not image.content_type.startswith("image/"):
#             raise HTTPException(status_code=400, detail="File must be an image")
#
#         # Read image data
#         image_data = await image.read()
#
#         # Extract face embedding
#         embedding = FaceRecognitionUtils.extract_face_embedding(image_data)
#
#         if embedding is None:
#             raise HTTPException(status_code=400, detail="No face detected in the image")
#
#         # Check if student already exists
#         existing_student = (
#             db.query(StudentFaces).filter(StudentFaces.student_id == student_id).first()
#         )
#
#         if existing_student:
#             # Update existing student's face embedding
#             existing_student.embedding = embedding.tolist()
#             message = "Student face updated successfully"
#         else:
#             # Create new student face record
#             new_student_face = StudentFaces(
#                 student_id=student_id, embedding=embedding.tolist()
#             )
#             db.add(new_student_face)
#             message = "Student face registered successfully"
#
#         db.commit()
#
#         return {"message": message, "student_id": student_id}
#
#     except HTTPException:
#         raise
#     except Exception as e:
#         db.rollback()
#         raise HTTPException(status_code=500, detail=f"Registration failed: {str(e)}")
#
#
# @router.get("/student/{student_id}/verify")
# async def get_student_for_verification(student_id: str, db: Session = Depends(get_db)):
#     """
#     Get student data for verification (used internally)
#     """
#     student = (
#         db.query(StudentFaces).filter(StudentFaces.student_id == student_id).first()
#     )
#
#     if not student:
#         raise HTTPException(status_code=404, detail="Student not found")
#
#     return {"student_id": student.student_id, "has_face_data": True}
