from rest_framework import viewsets
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from university.models import (
    UniversityModel,
    FacultyModel,
    DepartmentModel,
    GroupModel,
)
from professors.models import ProfessorProfileModel
from accounts.models import UniversityUrlsModel
from accounts.serializers import UniversityUrlListSerializer
from .serializers import (
    UniversityModelSerializer,
    FacultyModelSerializer,
    DepartmentModelSerializer,
    GroupModelSerializer,
)
from professors.serializers import ProfessorProfileModelSerializer
from rest_framework.permissions import IsAuthenticated
from core.permissions import IsUniversityOwnerOrReadOnly

from rest_framework_simplejwt.authentication import JWTAuthentication


class UniversityModelViewSet(viewsets.ModelViewSet):
    http_method_names = ["get", "put", "patch", "head", "options"]

    """
    ViewSet for managing universities in the educational system.

    This endpoint provides comprehensive university management functionality, allowing
    administrators to create and manage educational institutions within the system.
    Universities serve as the top-level organizational structure for all educational activities.

    **Key Features:**
    - Create and manage university institutions
    - University metadata and information management
    - Integration with faculty and department structures
    - Support for multi-university educational systems
    - University-specific configuration and settings
    """

    authentication_classes = [JWTAuthentication]

    permission_classes = [IsAuthenticated, IsUniversityOwnerOrReadOnly]
    queryset = UniversityModel.objects.all()
    serializer_class = UniversityModelSerializer

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return UniversityModel.objects.none()
        if user.is_superuser:
            return UniversityModel.objects.all()
        if hasattr(user, "professor_profile"):
            return UniversityModel.objects.filter(
                id=user.professor_profile.university_id
            )
        if hasattr(user, "universities"):
            return UniversityModel.objects.filter(user=user)
        return UniversityModel.objects.none()

    @swagger_auto_schema(
        tags=["Universities"],
        operation_summary="List all universities",
        operation_description="Retrieve a comprehensive list of all universities in the system with their organizational details and structure.",
        responses={
            200: openapi.Response(
                description="List of universities retrieved successfully",
                schema=UniversityModelSerializer(many=True),
            ),
            401: "Unauthorized - Authentication required",
            403: "Forbidden - Insufficient permissions",
        },
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Universities"],
        operation_summary="Retrieve a specific university",
        operation_description="Get detailed information about a specific university including its faculties, departments, and organizational structure.",
        responses={
            200: openapi.Response(
                description="University details retrieved successfully",
                schema=UniversityModelSerializer,
            ),
            404: "Not Found - University not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Universities"],
        operation_summary="Update a university",
        operation_description="Update an existing university's organizational structure, configuration, and institutional details.",
        request_body=UniversityModelSerializer,
        responses={
            200: openapi.Response(
                description="University updated successfully",
                schema=UniversityModelSerializer,
            ),
            400: "Bad Request - Invalid data provided",
            404: "Not Found - University not found",
            401: "Unauthorized - Authentication required",
            403: "Forbidden - Insufficient permissions",
        },
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Universities"],
        operation_summary="Partially update a university",
        operation_description="Update specific fields of an existing university's organizational structure, configuration, and institutional details.",
        request_body=UniversityModelSerializer,
        responses={
            200: openapi.Response(
                description="University partially updated successfully",
                schema=UniversityModelSerializer,
            ),
            400: "Bad Request - Invalid data provided",
            404: "Not Found - University not found",
            401: "Unauthorized - Authentication required",
            403: "Forbidden - Insufficient permissions",
        },
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)


class FacultyModelViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for managing faculties within universities.

    This endpoint handles faculty management within university structures. Faculties
    represent major academic divisions within universities and contain multiple departments.

    **Key Features:**
    - Create and manage faculties within universities
    - Faculty-specific academic organization and structure
    - Integration with university and department hierarchies
    - Support for faculty-specific educational programs and policies
    - Faculty metadata and administrative information management
    """

    authentication_classes = [JWTAuthentication]

    permission_classes = [IsAuthenticated, IsUniversityOwnerOrReadOnly]
    queryset = FacultyModel.objects.all()
    serializer_class = FacultyModelSerializer

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return FacultyModel.objects.none()
        if user.is_superuser:
            return FacultyModel.objects.all()
        if hasattr(user, "professor_profile"):
            university = user.professor_profile.university
            return FacultyModel.objects.filter(university=university)
        if hasattr(user, "universities"):
            return FacultyModel.objects.filter(university__user=user)
        return FacultyModel.objects.none()

    @swagger_auto_schema(
        tags=["Universities"],
        operation_summary="List all faculties",
        operation_description="Retrieve all faculties across all universities with their organizational details and department structures.",
        responses={
            200: openapi.Response(
                description="List of faculties retrieved successfully",
                schema=FacultyModelSerializer(many=True),
            ),
            401: "Unauthorized - Authentication required",
        },
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Universities"],
        operation_summary="Retrieve a specific faculty",
        operation_description="Get detailed information about a specific faculty including its departments and organizational structure.",
        responses={
            200: openapi.Response(
                description="Faculty details retrieved successfully",
                schema=FacultyModelSerializer,
            ),
            404: "Not Found - Faculty not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)


class DepartmentModelViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for managing departments within faculties.

    This endpoint handles department management within faculty structures. Departments
    represent specialized academic units that focus on specific fields of study.

    **Key Features:**
    - Create and manage departments within faculties
    - Department-specific academic programs and curriculum
    - Integration with faculty and group hierarchies
    - Support for department-specific subjects and courses
    - Department metadata and academic information management
    """

    permission_classes = [IsAuthenticated, IsUniversityOwnerOrReadOnly]
    queryset = DepartmentModel.objects.all()
    serializer_class = DepartmentModelSerializer
    authentication_classes = [JWTAuthentication]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return DepartmentModel.objects.none()
        if user.is_superuser:
            return DepartmentModel.objects.all()
        if hasattr(user, "professor_profile"):
            university = user.professor_profile.university
            return DepartmentModel.objects.filter(faculty__university=university)
        if hasattr(user, "universities"):
            return DepartmentModel.objects.filter(faculty__university__user=user)
        return DepartmentModel.objects.none()

    @swagger_auto_schema(
        tags=["Universities"],
        operation_summary="List all departments",
        operation_description="Retrieve all departments across all faculties with their academic programs and organizational details.",
        responses={
            200: openapi.Response(
                description="List of departments retrieved successfully",
                schema=DepartmentModelSerializer(many=True),
            ),
            401: "Unauthorized - Authentication required",
        },
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Universities"],
        operation_summary="Retrieve a specific department",
        operation_description="Get detailed information about a specific department including its groups and academic programs.",
        responses={
            200: openapi.Response(
                description="Department details retrieved successfully",
                schema=DepartmentModelSerializer,
            ),
            404: "Not Found - Department not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Universities"],
        operation_summary="Retrieve a specific student group",
        operation_description="Get detailed information about a specific student group including its academic schedule and cohort details.",
        responses={
            200: openapi.Response(
                description="Student group details retrieved successfully",
                schema=GroupModelSerializer,
            ),
            404: "Not Found - Student group not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)


class ProfessorProfileReadOnlyViewSet(viewsets.ReadOnlyModelViewSet):
    """
    ViewSet for managing professor profiles within universities.

    This endpoint handles professor profile management within university structures.
    Professors represent academic staff members who teach and conduct research.

    **Key Features:**
    - Create and manage professor profiles within universities
    - Professor-specific academic qualifications and experience
    - Integration with university and department hierarchies
    - Support for professor-specific educational programs and policies
    - Professor metadata and administrative information management
    """

    permission_classes = [IsAuthenticated, IsUniversityOwnerOrReadOnly]
    queryset = ProfessorProfileModel.objects.all()
    serializer_class = ProfessorProfileModelSerializer
    authentication_classes = [JWTAuthentication]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return ProfessorProfileModel.objects.none()
        if user.is_superuser:
            return ProfessorProfileModel.objects.all()
        if hasattr(user, "professor_profile"):
            university = user.professor_profile.university
            return ProfessorProfileModel.objects.filter(university=university)
        if hasattr(user, "universities"):
            return ProfessorProfileModel.objects.filter(university__user=user)
        return ProfessorProfileModel.objects.none()

    @swagger_auto_schema(
        tags=["Universities"],
        operation_summary="List all professor profiles",
        operation_description="Retrieve all professor profiles across all universities with their academic qualifications and experience.",
        responses={
            200: openapi.Response(
                description="List of professor profiles retrieved successfully",
                schema=ProfessorProfileModelSerializer(many=True),
            ),
            401: "Unauthorized - Authentication required",
        },
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Universities"],
        operation_summary="Retrieve a specific professor profile",
        operation_description="Get detailed information about a specific professor profile including their academic qualifications and experience.",
        responses={
            200: openapi.Response(
                description="Professor profile details retrieved successfully",
                schema=ProfessorProfileModelSerializer,
            ),
            404: "Not Found - Professor profile not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)


class UniversityUrlsViewset(viewsets.ReadOnlyModelViewSet):
    queryset = UniversityUrlsModel.objects.all()
    serializer_class = UniversityUrlListSerializer

    @swagger_auto_schema(
        tags=["Universities"],
        operation_summary="List all university urls for login code",
        operation_description="Retrieve all university urls with codes.",
        responses={
            200: openapi.Response(
                description="List of University urls retrieved successfully",
                schema=UniversityUrlListSerializer(many=True),
            ),
            401: "Bad request",
        },
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Universities"],
        operation_summary="Retrieve a specific university url",
        operation_description="Get detailed information about a specific university url.",
        responses={
            200: openapi.Response(
                description="University url details retrieved successfully",
                schema=ProfessorProfileModelSerializer,
            ),
            404: "Not Found - University url not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)
