from django.db import models
from students.models import StudentProfileModel
from course.models import CourseModel


class StudentSubjectModel(models.Model):
    student = models.ForeignKey(
        StudentProfileModel, on_delete=models.CASCADE, related_name="subjects"
    )
    subject = models.ForeignKey(
        CourseModel, on_delete=models.CASCADE, related_name="students"
    )
