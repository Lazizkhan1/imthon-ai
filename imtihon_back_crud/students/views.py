from rest_framework import viewsets, response, status, views, parsers
from rest_framework.decorators import action
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from core.permissions import HasValidAPIKey
from course.models import CourseLessonModel
from students.models import (
    StudentProfileModel,
    StudentCourseModel,
    StudentCourseProgressModel,
    StudentSessionModel,
    CheatingEvidenceModel,
    StudentAnswerModel,
    StudentTimetableModel,
)
from .serializers import (
    CheatingEvidenceModelCreateSerializer,
    StudentProfileModelSerializer,
    StudentCourseModelSerializer,
    StudentCourseProgressModelSerializer,
    StudentSessionModelSerializer,
    CheatingEvidenceModelSerializer,
    StudentAnswerModelSerializer,
    StudentTimetableModelSerializer,
    StudentSessionStartModelSerializer,
    StudentCourseSectionProgressModelSerializer,
)
from course.serializers import CourseSectionModelSerializer
from rest_framework import serializers
from rest_framework.permissions import IsAuthenticated
from core.permissions import IsStudentOwnerOrReadOnly
from rest_framework_simplejwt.authentication import JWTAuthentication
from django.db import models
from django.utils import timezone
from django.db.models import Count


class StudentViewSet(viewsets.ViewSet):
    """
    Unified Student API: All student info and actions in one place.
    Only the authenticated student can access/manipulate their own data.
    """

    permission_classes = [IsAuthenticated, IsStudentOwnerOrReadOnly]
    authentication_classes = [JWTAuthentication]

    @swagger_auto_schema(
        methods=["get"],
        operation_summary="Get my student profile",
        responses={200: StudentProfileModelSerializer},
        tags=["Student"],
    )
    @action(detail=False, methods=["get"], url_path="me")
    def me(self, request):
        user = request.user
        if not user.is_authenticated:
            return response.Response({"detail": "Not a student."}, status=404)
        profile = getattr(user, "student_profile", None)
        if not profile:
            return response.Response({"detail": "Not a student."}, status=404)
        return response.Response(StudentProfileModelSerializer(profile).data)

    @swagger_auto_schema(
        methods=["put", "patch"],
        operation_summary="Update my student profile",
        request_body=StudentProfileModelSerializer,
        responses={200: StudentProfileModelSerializer},
        tags=["Student"],
    )
    @action(detail=False, methods=["put", "patch"], url_path="me")
    def update_me(self, request):
        user = request.user
        if not user.is_authenticated:
            return response.Response({"detail": "Not a student."}, status=404)
        profile = getattr(user, "student_profile", None)
        if not profile:
            return response.Response({"detail": "Not a student."}, status=404)
        serializer = StudentProfileModelSerializer(
            profile, data=request.data, partial=(request.method == "PATCH")
        )
        serializer.is_valid(raise_exception=True)
        serializer.save()
        return response.Response(serializer.data)

    @swagger_auto_schema(
        methods=["GET"],
        operation_summary="Get My Statistics",
        responses={200: "Statistics data"},
        tags=["Student"],
    )
    @action(detail=False, methods=["GET"], url_path="my-statistics")
    def my_statistics(self, request):
        user = request.user
        if not user.is_authenticated:
            return response.Response({"detail": "Not authenticated."}, status=401)

        profile = getattr(user, "student_profile", None)
        if not profile:
            return response.Response({"detail": "Not a student."}, status=404)

        # Get all courses the student is enrolled in
        student_courses = StudentCourseModel.objects.filter(student=profile)

        statistics = []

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

            statistics.append(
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

        # Overall statistics
        total_courses = student_courses.count()
        completed_courses = student_courses.filter(is_completed=True).count()
        overall_progress = 0
        if total_courses > 0:
            overall_progress = (
                sum(stat["progress_percentage"] for stat in statistics) / total_courses
            )

        return response.Response(
            {
                "overall_statistics": {
                    "total_courses": total_courses,
                    "completed_courses": completed_courses,
                    "overall_progress_percentage": round(overall_progress, 2),
                },
                "course_statistics": statistics,
            }
        )

    @swagger_auto_schema(
        methods=["get"],
        operation_summary="Get my timetable",
        responses={200: StudentTimetableModelSerializer(many=True)},
        tags=["Student"],
    )
    @action(detail=False, methods=["get"], url_path="timetable")
    def timetable(self, request):
        user = request.user
        if not user.is_authenticated:
            return response.Response({"detail": "Not a student."}, status=404)
        profile = getattr(user, "student_profile", None)
        if not profile:
            return response.Response({"detail": "Not a student."}, status=404)
        timetables = StudentTimetableModel.objects.filter(group=profile.group)
        return response.Response(
            StudentTimetableModelSerializer(timetables, many=True).data
        )

    @swagger_auto_schema(
        methods=["get"],
        operation_summary="Get my sections by course id",
        responses={200: StudentCourseSectionProgressModelSerializer(many=True)},
        tags=["Student"],
    )
    @action(detail=False, methods=["get"], url_path="courses-sections")
    def courses_sections(self, request):
        user = request.user
        course_id = request.query_params.get("course_id")
        if course_id is None:
            return response.Response({"course_id": "parameter required"}, status=404)

        if not user.is_authenticated:
            return response.Response({"detail": "Not a student."}, status=404)
        profile = getattr(user, "student_profile", None)
        if not profile:
            return response.Response({"detail": "Not a student."}, status=404)

        courses = StudentCourseModel.objects.filter(
            student=profile, course__pk=course_id
        )

        if not courses.exists():
            return response.Response(
                {"detail": f"course with id {course_id} doesnt exists"}
            )

        sections_data = courses.first().course.sections.all()

        sections = StudentCourseSectionProgressModelSerializer(
            sections_data,
            many=True,
            context={"request": request},
        )

        return response.Response(sections.data)

    @swagger_auto_schema(
        methods=["get"],
        operation_summary="Get my courses",
        responses={200: StudentCourseModelSerializer(many=True)},
        tags=["Student"],
    )
    @action(detail=False, methods=["get"], url_path="courses")
    def courses(self, request):
        user = request.user
        if not user.is_authenticated:
            return response.Response({"detail": "Not a student."}, status=404)
        profile = getattr(user, "student_profile", None)
        if not profile:
            return response.Response({"detail": "Not a student."}, status=404)
        courses = StudentCourseModel.objects.filter(student=profile)
        return response.Response(StudentCourseModelSerializer(courses, many=True).data)

    @swagger_auto_schema(
        methods=["get"],
        operation_summary="Get my sessions",
        responses={200: StudentSessionModelSerializer(many=True)},
        tags=["Student"],
    )
    @action(detail=False, methods=["get"], url_path="sessions")
    def sessions(self, request):
        user = request.user
        if not user.is_authenticated:
            return response.Response({"detail": "Not a student."}, status=404)
        profile = getattr(user, "student_profile", None)
        if not profile:
            return response.Response({"detail": "Not a student."}, status=404)
        sessions = StudentSessionModel.objects.filter(student=profile)
        return response.Response(
            StudentSessionModelSerializer(sessions, many=True).data
        )

    @swagger_auto_schema(
        methods=["get"],
        operation_summary="Get my session by assignment id",
        responses={200: StudentSessionModelSerializer()},
        tags=["Student"],
    )
    @action(detail=False, methods=["get"], url_path="session")
    def session(self, request):

        user = request.user
        if not user.is_authenticated:
            return response.Response({"detail": "Not a student."}, status=404)
        profile = getattr(user, "student_profile", None)
        if not profile:
            return response.Response({"detail": "Not a student."}, status=404)
        assignment = request.query_params.get("assignment_id")
        if not assignment:
            return response.Response(
                {"error": "assignmet id was not provided"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        sessions = StudentSessionModel.objects.filter(
            student=profile, assignment__pk=assignment
        )
        if sessions.exists():
            return response.Response(
                StudentSessionModelSerializer(sessions.first()).data
            )
        return response.Response(
            {"error": "session with this assignmet id was not found"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    @swagger_auto_schema(
        methods=["get"],
        operation_summary="Get my answers",
        responses={200: StudentAnswerModelSerializer(many=True)},
        tags=["Student"],
    )
    @action(detail=False, methods=["get"], url_path="answers")
    def answers(self, request):
        user = request.user
        if not user.is_authenticated:
            return response.Response({"detail": "Not a student."}, status=404)
        profile = getattr(user, "student_profile", None)
        if not profile:
            return response.Response({"detail": "Not a student."}, status=404)
        answers = StudentAnswerModel.objects.filter(session__student=profile)
        return response.Response(StudentAnswerModelSerializer(answers, many=True).data)

    @swagger_auto_schema(
        methods=["get"],
        operation_summary="Get my cheating evidence",
        responses={200: CheatingEvidenceModelSerializer(many=True)},
        tags=["Student"],
    )
    @action(detail=False, methods=["get"], url_path="cheating-evidence")
    def cheating_evidence(self, request):
        user = request.user
        if not user.is_authenticated:
            return response.Response({"detail": "Not a student."}, status=404)
        profile = getattr(user, "student_profile", None)
        if not profile:
            return response.Response({"detail": "Not a student."}, status=404)
        evidence = CheatingEvidenceModel.objects.filter(session__student=profile)
        return response.Response(
            CheatingEvidenceModelSerializer(
                evidence, many=True, context={"request": request}
            ).data
        )

    @swagger_auto_schema(
        methods=["post"],
        operation_summary="Start Session",
        request_body=StudentSessionStartModelSerializer,
        responses={200: StudentSessionModelSerializer()},
        tags=["Student"],
    )
    @action(detail=False, methods=["post"], url_path="session-start")
    def session_start(self, request):
        user = request.user

        if not user.is_authenticated:
            return response.Response({"detail": "Not a student."}, status=404)
        profile = getattr(user, "student_profile", None)
        if not profile:
            return response.Response({"detail": "Not a student."}, status=404)

        if profile.sessions.filter(end_time=None).exists():
            return response.Response(
                {"detail": "You have session which was not ended."}, status=404
            )

        data = request.data
        data["student"] = profile
        print(data["student"])
        serialized_data = StudentSessionStartModelSerializer(data=data)

        if serialized_data.is_valid(raise_exception=True):
            instance = serialized_data.save(student=profile)
            return response.Response(
                data=StudentSessionModelSerializer(instance=instance).data,
                status=status.HTTP_200_OK,
            )

        return response.Response(
            serialized_data.errors, status=status.HTTP_400_BAD_REQUEST
        )

    @swagger_auto_schema(
        methods=["patch"],
        operation_summary="End Session",
        request_body=type(
            "StudentSessionInputSerializer",
            (serializers.Serializer,),
            {
                "session_id": serializers.IntegerField(),
            },
        ),
        responses={200: StudentSessionModelSerializer()},
        tags=["Student"],
    )
    @action(detail=False, methods=["patch"], url_path="session-end")
    def session_end(self, request):
        user = request.user

        if not user.is_authenticated:
            return response.Response({"detail": "Not authenticated."}, status=404)
        profile = getattr(user, "student_profile", None)
        if not profile:
            return response.Response({"detail": "Not a student."}, status=404)

        session_id = request.data.get("session_id")
        if session_id is None:
            return response.Response({"detail": "Session id not provided"}, status=404)

        session = profile.sessions.filter(id=session_id, end_time=None).first()
        if not session:
            return response.Response(
                {"detail": f"No active session found with id: {session_id}."},
                status=404,
            )

        # Step 1: Calculate cheating score (same as before)
        counts = session.cheating_evidence.values("type").annotate(count=Count("id"))
        count_map = {item["type"]: item["count"] for item in counts}

        metrics = {
            "device": 1 if count_map.get("device", 0) > 0 else 0,
            "multiple_people": 1 if count_map.get("multiple_people", 0) > 0 else 0,
            "audio": 1 if count_map.get("audio", 0) > 0 else 0,
            "ai": 1 if count_map.get("ai", 0) > 0 else 0,
        }

        raw_tab_switch = count_map.get("tab_switch", 0)
        ts_norm = min(raw_tab_switch / 5.0, 1.0)
        metrics["tab_switch"] = ts_norm

        weights = {
            "device": 0.20,
            "multiple_people": 0.20,
            "audio": 0.20,
            "ai": 0.20,
            "tab_switch": 0.20,
        }

        raw_score = sum(weights[key] * (1 - metrics[key]) for key in weights)
        score_percent = int(round(raw_score * 100))
        session.cheating_score = 100 - score_percent

        # Step 2: Calculate grade with equal distribution of max_grade
        assignment = session.assignment
        max_grade = assignment.max_grade

        # Count total gradable questions (MCQ + True/False)
        total_gradable_questions = assignment.questions.filter(
            models.Q(type="mcq") | models.Q(type="true_false")
        ).count()

        if total_gradable_questions > 0:
            points_per_question = max_grade / total_gradable_questions

            # Count correct MCQ answers
            correct_mcq_count = session.answers.filter(
                question__type="mcq", choice__is_correct=True
            ).count()

            # Count correct True/False answers
            correct_tf_count = session.answers.filter(
                question__type="true_false",
                true_false_answer=models.F("question__true_false_answer"),
            ).count()

            total_correct_answers = correct_mcq_count + correct_tf_count
            earned_points = total_correct_answers * points_per_question

            session.grade = round(earned_points)
        else:
            session.grade = 0

        # End the session
        session.end_time = timezone.now()
        session.is_live = False
        session.save()

        return response.Response(
            data=StudentSessionModelSerializer(session).data, status=status.HTTP_200_OK
        )

    @swagger_auto_schema(
        methods=["post"],
        operation_summary="Submit an answer to a question",
        request_body=StudentAnswerModelSerializer,
        responses={200: StudentAnswerModelSerializer()},
        tags=["Student"],
    )
    @action(detail=False, methods=["post"], url_path="answer-question")
    def answer_question(self, request):
        user = request.user

        # Ensure the user is authenticated and is a student
        if not user.is_authenticated:
            return response.Response({"detail": "Authentication required."}, status=401)

        profile = getattr(user, "student_profile", None)
        if not profile:
            return response.Response({"detail": "Not a student."}, status=403)

        # Validate and save answer
        serialized_data = StudentAnswerModelSerializer(
            data=request.data, context={"request": request}
        )

        if serialized_data.is_valid(raise_exception=True):
            instance = serialized_data.save()
            return response.Response(
                data=StudentAnswerModelSerializer(instance).data,
                status=status.HTTP_200_OK,
            )

        return response.Response(
            serialized_data.errors, status=status.HTTP_400_BAD_REQUEST
        )

    @swagger_auto_schema(
        methods=["post"],
        operation_summary="Submit an answer to a question",
        request_body=StudentAnswerModelSerializer(many=True),
        responses={200: StudentAnswerModelSerializer(many=True)},
        tags=["Student"],
    )
    @action(detail=False, methods=["post"], url_path="answer-question-batch")
    def answer_question_bacth(self, request):
        user = request.user

        # Ensure the user is authenticated and is a student
        if not user.is_authenticated:
            return response.Response({"detail": "Authentication required."}, status=401)

        profile = getattr(user, "student_profile", None)
        if not profile:
            return response.Response({"detail": "Not a student."}, status=403)

        # Validate and save answer
        serialized_data = StudentAnswerModelSerializer(
            data=request.data, context={"request": request}, many=True
        )

        if serialized_data.is_valid(raise_exception=True):
            instance = serialized_data.save()
            return response.Response(
                data=StudentAnswerModelSerializer(instance, many=True).data,
                status=status.HTTP_200_OK,
            )

        return response.Response(
            serialized_data.errors, status=status.HTTP_400_BAD_REQUEST
        )


class StudentProgressModelViewset(viewsets.ModelViewSet):
    queryset = StudentCourseProgressModel.objects.all()
    authentication_classes = [JWTAuthentication]
    serializer_class = StudentCourseProgressModelSerializer

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return StudentCourseProgressModel.objects.none()
        profile = getattr(user, "student_profile", None)
        if not profile:
            return StudentCourseProgressModel.objects.none()
        return StudentCourseProgressModel.objects.filter(
            student_course__student=profile
        )

    @swagger_auto_schema(
        tags=["Student Progress"],
        operation_description="List all progress records for the current authenticated student",
        responses={200: StudentCourseProgressModelSerializer(many=True)},
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Student Progress"],
        operation_summary="Create a new progress",
        operation_description="Create a new progress record for the current student",
        request_body=StudentCourseProgressModelSerializer,
        responses={
            201: StudentCourseProgressModelSerializer,
            400: "Bad Request - Invalid data provided",
            401: "Unauthorized - Authentication required",
        },
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Student Progress"],
        operation_description="Retrieve a specific progress record by ID",
        responses={200: StudentCourseProgressModelSerializer()},
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Student Progress"],
        operation_description="Retrieve by lesson id or create",
        responses={200: StudentCourseProgressModelSerializer()},
    )
    @action(methods=["GET"], url_path="retrieve-progress-by-lesson", detail=False)
    def retrieve_progress(self, request, *args, **kwargs):

        lesson_id = request.query_params.get("lesson_id")
        if not lesson_id:
            return response.Response({"error": "lesson id not given"})
        if instance := StudentCourseProgressModel.objects.filter(
            lesson__pk=lesson_id
        ).exists():
            return response.Response(
                StudentCourseProgressModelSerializer(
                    instance=instance, context={"request": request}
                ).data
            )
        data = {"lesson": lesson_id}
        serializer = StudentCourseProgressModelSerializer(
            data=data, context={"request": request}
        )
        serializer.is_valid(raise_exception=True)
        instance = serializer.save()
        return response.Response(
            StudentCourseProgressModelSerializer(
                instance=instance, context={"request": request}
            ).data
        )

    @swagger_auto_schema(
        tags=["Student Progress"],
        operation_description="Update a specific progress record by ID",
        request_body=StudentCourseProgressModelSerializer,
        responses={200: StudentCourseProgressModelSerializer()},
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Student Progress"],
        operation_description="Partially update a specific progress record by ID",
        request_body=StudentCourseProgressModelSerializer,
        responses={200: StudentCourseProgressModelSerializer()},
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Student Progress"],
        operation_description="Delete a specific progress record by ID",
        responses={204: "Deleted successfully"},
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class CheatingEvidenceView(viewsets.ViewSet):

    permission_classes = [HasValidAPIKey]
    parser_classes = [parsers.MultiPartParser, parsers.JSONParser]

    @swagger_auto_schema(
        operation_summary="Submit Cheating evidence",
        request_body=CheatingEvidenceModelCreateSerializer,
        responses={200: CheatingEvidenceModelSerializer()},
        tags=["Services"],
    )
    def create(self, request):
        data = request.data

        serializer = CheatingEvidenceModelCreateSerializer(
            data=data, context={"request": request}
        )

        serializer.is_valid(raise_exception=True)
        evidence = serializer.save()

        return response.Response(
            data=CheatingEvidenceModelSerializer(
                evidence, context={"request": request}
            ).data,
            status=status.HTTP_200_OK,
        )

    @swagger_auto_schema(
        operation_summary="Submit liveness of student",
        request_body=type(
            "IsLiveSerializer",
            (serializers.Serializer,),
            {
                "is_live": serializers.BooleanField(),
                "session_id": serializers.IntegerField(),
            },
        ),
        responses={200: StudentSessionModelSerializer()},
        tags=["Services"],
    )
    @action(detail=False, methods=["post"], url_path="live-check")
    def live_check(self, request):

        data = request.data
        session_id = data.get("session_id")
        is_live = data.get("is_live")
        if session_id is None or is_live is None:
            return response.Response(
                {"status": "you must pass exactly session_id and is_live"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        session = StudentSessionModel.objects.filter(
            id=session_id, end_time__isnull=True
        ).first()

        if not session:
            return response.Response(
                {"status": "session_id doesnt exists"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        session.is_live = True
        session.save()
        return response.Response(
            data=StudentSessionModelSerializer(instance=session).data,
            status=status.HTTP_200_OK,
        )


class VerificationStudentFace(viewsets.ViewSet):

    permission_classes = [HasValidAPIKey]
    parser_classes = [parsers.MultiPartParser, parsers.JSONParser]
    authentication_classes = [JWTAuthentication]

    @swagger_auto_schema(
        operation_summary="Update Face verification",
        tags=["Services"],
    )
    @action(detail=False, methods=["post"], url_path=r"updae-face-verification")
    def updae_face_verification(self, request):
        user = request.user
        if not getattr(user, "student_profile", None):
            return response.Response(
                {"error": "you are not a student"}, status=status.HTTP_400_BAD_REQUEST
            )

        user.student_profile.face_verification = True
        user.student_profile.save()
        return response.Response(
            status=status.HTTP_200_OK,
        )
