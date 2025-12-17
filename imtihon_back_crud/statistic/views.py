from django.db.models import Count, Case, When, IntegerField, FloatField, F, Q
from rest_framework.decorators import action
from rest_framework import response, viewsets, serializers
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from students.models import StudentProfileModel, StudentCourseProgressModel
from course.models import CourseModel, CourseLessonModel
from students.models import StudentCourseModel
from statistic.serializers import (
    CourseStatisticsResponseSerializer,
    GroupStatisticsResponseSerializer,
    StudentStatisticsResponseSerializer,
)
from professors.models import ProfessorGroupModel
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework.permissions import IsAuthenticated


class StatisticsViewSet(viewsets.GenericViewSet):
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsAuthenticated]

    @swagger_auto_schema(
        method="GET",
        operation_summary="Get Group Statistics",
        operation_description="Retrieve statistics for all groups taught by the professor with student progress details",
        responses={
            200: GroupStatisticsResponseSerializer(),
            401: openapi.Response("Unauthorized"),
            403: openapi.Response("Forbidden - Not a professor"),
        },
        manual_parameters=[
            openapi.Parameter(
                "Authorization",
                openapi.IN_HEADER,
                description="Bearer token for authentication",
                type=openapi.TYPE_STRING,
                required=True,
            )
        ],
        tags=["Statistics"],
    )
    @action(detail=False, methods=["GET"], url_path="group-statistics")
    def group_statistics(self, request):
        user = request.user
        if not user.is_authenticated:
            return response.Response({"detail": "Not authenticated."}, status=401)

        # Check if user is a professor
        professor = getattr(user, "professor_profile", None)
        if not professor:
            return response.Response({"detail": "Not a professor."}, status=403)

        # Get groups taught by this professor
        professor_groups = ProfessorGroupModel.objects.filter(professor=professor)

        group_stats = []

        for prof_group in professor_groups:
            group = prof_group.group

            # Get all students in this group
            students = StudentProfileModel.objects.filter(group=group)

            # Get all courses for this group
            courses = CourseModel.objects.filter(
                student_courses__student__group=group
            ).distinct()

            group_course_stats = []

            for course in courses:
                # Count total lessons in this course
                total_lessons = CourseLessonModel.objects.filter(
                    section__course=course
                ).count()

                if total_lessons == 0:
                    continue

                # Get progress for all students in this group for this course
                student_progress = []
                total_completed = 0
                total_students = 0

                for student in students:
                    try:
                        student_course = StudentCourseModel.objects.get(
                            student=student, course=course
                        )
                        completed_lessons = StudentCourseProgressModel.objects.filter(
                            student_course=student_course, is_completed=True
                        ).count()

                        progress_percentage = (completed_lessons / total_lessons) * 100

                        student_progress.append(
                            {
                                "student_id": student.id,
                                "student_name": student.full_name
                                or f"{student.first_name} {student.second_name or ''}",
                                "student_id_number": student.student_id_number,
                                "completed_lessons": completed_lessons,
                                "progress_percentage": round(progress_percentage, 2),
                            }
                        )

                        total_completed += completed_lessons
                        total_students += 1

                    except StudentCourseModel.DoesNotExist:
                        # Student not enrolled in this course
                        continue

                # Calculate group average for this course
                group_avg_percentage = 0
                if total_students > 0:
                    total_possible_lessons = total_lessons * total_students
                    group_avg_percentage = (
                        total_completed / total_possible_lessons
                    ) * 100

                group_course_stats.append(
                    {
                        "course_id": course.id,
                        "course_name": course.name,
                        "course_code": course.code,
                        "total_lessons": total_lessons,
                        "group_avg_percentage": round(group_avg_percentage, 2),
                        "student_count": total_students,
                        "students": student_progress,
                    }
                )

            group_stats.append(
                {
                    "group_id": group.id,
                    "group_name": group.name,
                    "total_students": students.count(),
                    "courses": group_course_stats,
                }
            )

        return response.Response(
            {"professor_name": professor.name, "group_statistics": group_stats}
        )

    @swagger_auto_schema(
        method="GET",
        operation_summary="Get Student Statistics",
        operation_description="Retrieve detailed statistics for students. Professors see all students in their groups, students see only their own statistics.",
        responses={
            200: StudentStatisticsResponseSerializer(),
            401: openapi.Response("Unauthorized"),
            403: openapi.Response("Forbidden - Not authorized"),
        },
        manual_parameters=[
            openapi.Parameter(
                "Authorization",
                openapi.IN_HEADER,
                description="Bearer token for authentication",
                type=openapi.TYPE_STRING,
                required=True,
            ),
            openapi.Parameter(
                "student_id",
                openapi.IN_QUERY,
                description="Optional student ID filter (for professors only)",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
        ],
        tags=["Statistics"],
    )
    @action(detail=False, methods=["GET"], url_path="student-statistics")
    def student_statistics(self, request):
        user = request.user
        if not user.is_authenticated:
            return response.Response({"detail": "Not authenticated."}, status=401)

        student_id = request.query_params.get("student_id")

        # Check if user is a professor
        professor = getattr(user, "professor_profile", None)
        if professor:
            # Professor can view all students in their groups
            professor_groups = ProfessorGroupModel.objects.filter(professor=professor)
            group_ids = professor_groups.values_list("group_id", flat=True)
            students = StudentProfileModel.objects.filter(group_id__in=group_ids)

            # Filter by specific student if provided
            if student_id:
                students = students.filter(id=student_id)

        else:
            # Check if user is a student
            student_profile = getattr(user, "student_profile", None)
            if not student_profile:
                return response.Response({"detail": "Not authorized."}, status=403)
            students = StudentProfileModel.objects.filter(id=student_profile.id)

        student_stats = []

        for student in students:
            # Get all courses for this student
            student_courses = StudentCourseModel.objects.filter(student=student)

            student_course_stats = []
            total_courses = student_courses.count()
            completed_courses = student_courses.filter(is_completed=True).count()
            overall_progress = 0

            for student_course in student_courses:
                course = student_course.course

                # Count total lessons in this course
                total_lessons = CourseLessonModel.objects.filter(
                    section__course=course
                ).count()

                # Count completed lessons for this course
                completed_lessons = StudentCourseProgressModel.objects.filter(
                    student_course=student_course, is_completed=True
                ).count()

                # Calculate progress percentage
                progress_percentage = 0
                if total_lessons > 0:
                    progress_percentage = (completed_lessons / total_lessons) * 100
                    overall_progress += progress_percentage

                student_course_stats.append(
                    {
                        "course_id": course.id,
                        "course_name": course.name,
                        "course_code": course.code,
                        "total_lessons": total_lessons,
                        "completed_lessons": completed_lessons,
                        "progress_percentage": round(progress_percentage, 2),
                        "is_course_completed": student_course.is_completed or False,
                        "grade": student_course.grade,
                    }
                )

            # Calculate overall progress average
            if total_courses > 0:
                overall_progress = overall_progress / total_courses

            student_stats.append(
                {
                    "student_id": student.id,
                    "student_name": student.full_name
                    or f"{student.first_name} {student.second_name or ''}",
                    "student_id_number": student.student_id_number,
                    "group_name": student.group.name if student.group else "No Group",
                    "total_courses": total_courses,
                    "completed_courses": completed_courses,
                    "overall_progress_percentage": round(overall_progress, 2),
                    "courses": student_course_stats,
                }
            )

        return response.Response({"student_statistics": student_stats})

    @swagger_auto_schema(
        method="GET",
        operation_summary="Get Professor Course Statistics",
        operation_description="Retrieve detailed statistics for all courses taught by the professor",
        responses={
            200: CourseStatisticsResponseSerializer(),
            401: openapi.Response("Unauthorized"),
            403: openapi.Response("Forbidden - Not a professor"),
        },
        manual_parameters=[
            openapi.Parameter(
                "Authorization",
                openapi.IN_HEADER,
                description="Bearer token for authentication",
                type=openapi.TYPE_STRING,
                required=True,
            ),
            openapi.Parameter(
                "course_id",
                openapi.IN_QUERY,
                description="Optional course ID filter",
                type=openapi.TYPE_INTEGER,
                required=False,
            ),
        ],
        tags=["Statistics"],
    )
    @action(detail=False, methods=["GET"], url_path="professor-course-statistics")
    def professor_course_statistics(self, request):
        user = request.user
        if not user.is_authenticated:
            return response.Response({"detail": "Not authenticated."}, status=401)

        professor = getattr(user, "professor_profile", None)
        if not professor:
            return response.Response({"detail": "Not a professor."}, status=403)

        course_id = request.query_params.get("course_id")

        # Get courses taught by this professor
        professor_courses = CourseModel.objects.filter(
            professors__professor=professor
        ).distinct()

        if course_id:
            professor_courses = professor_courses.filter(id=course_id)

        course_stats = []

        for course in professor_courses:
            # Count total lessons
            total_lessons = CourseLessonModel.objects.filter(
                section__course=course
            ).count()

            # Get all students enrolled in this course
            student_courses = StudentCourseModel.objects.filter(course=course)
            total_students = student_courses.count()

            # Calculate average progress
            total_completed_lessons = 0
            student_progress_data = []

            for student_course in student_courses:
                completed_lessons = StudentCourseProgressModel.objects.filter(
                    student_course=student_course, is_completed=True
                ).count()

                progress_percentage = 0
                if total_lessons > 0:
                    progress_percentage = (completed_lessons / total_lessons) * 100

                total_completed_lessons += completed_lessons

                student_progress_data.append(
                    {
                        "student_id": student_course.student.id,
                        "student_name": student_course.student.full_name
                        or f"{student_course.student.first_name} {student_course.student.second_name or ''}",
                        "progress_percentage": round(progress_percentage, 2),
                        "completed_lessons": completed_lessons,
                    }
                )

            # Calculate course average
            course_avg_percentage = 0
            if total_students > 0 and total_lessons > 0:
                total_possible_lessons = total_lessons * total_students
                course_avg_percentage = (
                    total_completed_lessons / total_possible_lessons
                ) * 100

            course_stats.append(
                {
                    "course_id": course.id,
                    "course_name": course.name,
                    "course_code": course.code,
                    "total_lessons": total_lessons,
                    "total_students": total_students,
                    "course_avg_percentage": round(course_avg_percentage, 2),
                    "students": student_progress_data,
                }
            )

        return response.Response(
            {"professor_name": professor.name, "course_statistics": course_stats}
        )
