from rest_framework import viewsets, response, status
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from rest_framework.permissions import IsAuthenticated
from rest_framework.decorators import action
from students.models.student_session import StudentSessionModel
from professors.models import ProfessorProfileModel
from .serializers import ProfessorProfileModelSerializer, ProfessorGroupModelSerializer
from course.models import CourseModel
from course.serializers import CourseModelSerializer
from students.serializers import (
    StudentSessionModelSerializer,
    StudentTimeTablesubjectModelSerializer,
)
from django.utils import timezone
from rest_framework_simplejwt.authentication import JWTAuthentication
from students.models import CheatingEvidenceModel
from students.serializers import CheatingEvidenceModelSerializer


class ProfessorViewsets(viewsets.GenericViewSet):

    queryset = ProfessorProfileModel.objects.all()
    serializer_class = ProfessorProfileModelSerializer
    permission_classes = [IsAuthenticated]
    authentication_classes = [JWTAuthentication]

    @swagger_auto_schema(
        methods=["get"],
        operation_summary="Get professors timetable",
        responses={200: StudentTimeTablesubjectModelSerializer},
        tags=["Professor"],
    )
    @action(methods=["GET"], detail=False, url_path="get-schedule")
    def get_schedule(self, request, *args, **kwargs):
        if not getattr(request.user, "professor_profile", None):
            return response.Response(
                {"error": "you are not professor"}, status=status.HTTP_400_BAD_REQUEST
            )

        professor_profile = request.user.professor_profile

        timetable_subjects = professor_profile.timetable_subjects.all()

        timetable_serialized = StudentTimeTablesubjectModelSerializer(
            timetable_subjects, many=True
        )

        return response.Response(data=timetable_serialized.data)

    @swagger_auto_schema(
        methods=["get"],
        operation_summary="Get professors todays lessons",
        responses={200: StudentTimeTablesubjectModelSerializer},
        tags=["Professor"],
    )
    @action(methods=["GET"], detail=False, url_path="todays-lessons")
    def todays_lessons(self, request, *args, **kwargs):
        if not getattr(request.user, "professor_profile", None):
            return response.Response(
                {"error": "you are not professor"}, status=status.HTTP_400_BAD_REQUEST
            )

        professor_profile = request.user.professor_profile

        WEEKDAYS = [
            "monday",
            "tuesday",
            "wednesday",
            "thursday",
            "friday",
            "saturday",
            "sunday",
        ]
        today_name = WEEKDAYS[timezone.localdate().weekday()]

        timetable_subjects = professor_profile.timetable_subjects.filter(
            day=today_name
        ).order_by("start_time")
        timetable_serialized = StudentTimeTablesubjectModelSerializer(
            timetable_subjects, many=True
        )

        return response.Response(data=timetable_serialized.data)

    @swagger_auto_schema(
        methods=["get"],
        operation_summary="Get students cheating evidences",
        responses={200: CheatingEvidenceModelSerializer(many=True)},
        tags=["Professor"],
    )
    @action(methods=["GET"], detail=False, url_path="get-cheating-evidence")
    def get_cheating_evidence(self, request, *args, **kwargs):
        if not getattr(request.user, "professor_profile", None):
            return response.Response(
                {"error": "you are not professor"}, status=status.HTTP_400_BAD_REQUEST
            )

        professor_profile = request.user.professor_profile
        cheatings = CheatingEvidenceModel.objects.filter(
            session__assignment__professor=professor_profile
        )
        return response.Response(
            data=CheatingEvidenceModelSerializer(
                cheatings, many=True, context={"request": request}
            ).data
        )

    @swagger_auto_schema(
        methods=["get"],
        operation_summary="Get professors courses",
        responses={200: CourseModelSerializer},
        tags=["Professor"],
    )
    @action(methods=["GET"], detail=False, url_path="professor-subjects")
    def professor_subjects(self, request, *args, **kwargs):
        if not getattr(request.user, "professor_profile", None):
            return response.Response(
                {"error": "you are not professor"}, status=status.HTTP_400_BAD_REQUEST
            )

        professor_profile = request.user.professor_profile
        professor_subjects = CourseModel.objects.filter(
            professors__professor=professor_profile
        )

        return response.Response(
            CourseModelSerializer(professor_subjects, many=True).data
        )

    @swagger_auto_schema(
        methods=["get"],
        operation_summary="Get all students session by assignment id",
        responses={200: StudentSessionModelSerializer(many=True)},
        tags=["Professor"],
    )
    @action(detail=False, methods=["get"], url_path="sessions")
    def student_sessions(self, request):
        user = request.user
        if not user.is_authenticated:
            return response.Response({"detail": "Not a professor."}, status=404)
        profile = getattr(user, "professor_profile", None)
        if not profile:
            return response.Response({"detail": "Not a professor."}, status=404)

        assignment = request.query_params.get("assignment_id")
        if not assignment:
            return response.Response(
                {"error": "assignmet id was not provided"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        sessions = StudentSessionModel.objects.filter(
            assignment__professor=profile, assignment__pk=assignment
        )
        if sessions.exists():
            return response.Response(
                StudentSessionModelSerializer(sessions, many=True).data
            )
        return response.Response(
            {"error": "session with this assignmet id was not found"},
            status=status.HTTP_400_BAD_REQUEST,
        )

    @swagger_auto_schema(
        methods=["get"],
        operation_summary="Get professors courses",
        responses={200: CourseModelSerializer},
        tags=["Professor"],
    )
    @action(methods=["GET"], detail=False, url_path="attandance-statistics")
    def attandance_statistics(self, request, *args, **kwargs):
        # if not getattr(request.user, "professor_profile", None):
        return response.Response(
            {"error": "you are not professor"}, status=status.HTTP_400_BAD_REQUEST
        )

        professor_profile = request.user.professor_profile
        professor_subjects = professor_profile.professor_subjects.all()

    @swagger_auto_schema(
        methods=["get"],
        operation_summary="Get professors groups",
        responses={200: ProfessorGroupModelSerializer},
        tags=["Professor"],
    )
    @action(methods=["GET"], detail=False, url_path="groups")
    def groups_of_professor(self, request):
        if not getattr(request.user, "professor_profile", None):
            return response.Response(
                {"error": "you are not professor"}, status=status.HTTP_400_BAD_REQUEST
            )
        groups = request.user.professor_profile.groups.all()

        return response.Response(ProfessorGroupModelSerializer(groups, many=True).data)
