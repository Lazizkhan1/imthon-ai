from django.shortcuts import render
from rest_framework import viewsets
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi
from assignments.models import (
    AssignmentModel,
    AssignmentAttachmentsModel,
    AssignmentsGroupModel,
    QuestionModel,
    QuestionChoiceModel,
)
from .serializers import (
    AssignmentModelSerializer,
    AssignmentAttachmentsModelSerializer,
    AssignmentsGroupModelSerializer,
    QuestionModelSerializer,
    QuestionChoiceModelSerializer,
    BatchQuestionSerializer,
    AssignmentCreateSerializer,
)
from django.db import transaction
from rest_framework.parsers import MultiPartParser, FormParser
from rest_framework_simplejwt.authentication import JWTAuthentication
from rest_framework import permissions
from core.permissions import (
    IsProfessorOrReadOnly,
    IsProfessorsGroupAssignmentOrReadOnly,
)
from django.core.exceptions import ValidationError
from course.models import CourseModel
from rest_framework import serializers
from .serializers import QuestionCreateSerializer
from rest_framework.decorators import action
from rest_framework import views
from .filters import (
    AssignmentModelFilterSet,
    QuestionModelFilterSet,
    QuestionModelChoiceFilterSet,
)
from django_filters.rest_framework import DjangoFilterBackend


class AssignmentModelViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing assignments in the educational system.

    This endpoint provides CRUD operations for assignments, which are the core assessment
    components in the educational system. Assignments can be of different types including
    homework, exams, projects, and quizzes.

    **Assignment Types:**
    - `hw`: Homework assignments
    - `exam`: Examination assignments
    - `project`: Project-based assignments
    - `quiz`: Quiz assignments

    **Key Features:**
    - Create, read, update, and delete assignments
    - Assign assignments to specific course and professors
    - Set time constraints with start and end times
    - Define maximum grades for assessment
    - Include detailed descriptions for student guidance
    """

    queryset = AssignmentModel.objects.all()
    serializer_class = AssignmentModelSerializer
    authentication_classes = [JWTAuthentication]
    permission_classes = [IsProfessorOrReadOnly]
    filter_backends = [DjangoFilterBackend]
    filterset_class = AssignmentModelFilterSet

    def get_serializer_class(self):
        if self.action == "create":
            return AssignmentCreateSerializer
        return AssignmentModelSerializer

    def perform_create(self, serializer):
        user = self.request.user
        professor = getattr(user, "professor_profile", None)
        if not professor:
            raise serializers.ValidationError("Only professors can create assignments.")
        course_id = self.request.data.get("course")
        if not course_id:
            raise serializers.ValidationError("course is required.")

        from professors.models import ProfessorsSubjectModel

        try:
            course = CourseModel.objects.get(id=course_id)
        except CourseModel.DoesNotExist:
            raise serializers.ValidationError("course not found.")
        # Check that this course is assigned to this professor
        if not ProfessorsSubjectModel.objects.filter(
            professor=professor, subject=course
        ).exists():
            raise serializers.ValidationError(
                "You can only assign course that are assigned to you as a professor."
            )
        serializer.save(professor=professor, course=course)

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return AssignmentModel.objects.none()
        # Professors see their own assignments
        if hasattr(user, "professor_profile"):
            return AssignmentModel.objects.filter(professor=user.professor_profile)
        # University owners see all assignments for their university
        if hasattr(user, "universities"):
            return AssignmentModel.objects.filter(professor__university__user=user)
        # Students see assignments for their university or group
        if hasattr(user, "student_profile"):
            student = user.student_profile
            return AssignmentModel.objects.filter(groups__group=student.group)
        return AssignmentModel.objects.none()

    @swagger_auto_schema(
        tags=["Assignments"],
        operation_summary="List all assignment types",
        operation_description="Retrieve a list of all assignment types",
        responses={
            200: openapi.Response(
                description="List of assignment types retrieved successfully",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "types": openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(
                                type=openapi.TYPE_STRING,
                                enum=[
                                    "hw",
                                    "exam",
                                    "project",
                                    "quiz",
                                ],  # optional, for clarity
                            ),
                            description="List of assignment type codes",
                        )
                    },
                ),
            ),
            401: "Unauthorized - Authentication required",
            403: "Forbidden - Insufficient permissions",
        },
    )
    @action(methods=["GET"], detail=False, url_path="get-assignment-types")
    def get_assignment_types(self, request, *args, **kwargs):
        return views.Response({"types": ["hw", "exam", "project", "quiz"]})

    @swagger_auto_schema(
        tags=["Assignments"],
        operation_summary="List all assignments",
        operation_description="Retrieve a list of all assignments in the system with their details including course, professor, type, and time constraints.",
        responses={
            200: openapi.Response(
                description="List of assignments retrieved successfully",
                schema=AssignmentModelSerializer(many=True),
            ),
            401: "Unauthorized - Authentication required",
            403: "Forbidden - Insufficient permissions",
        },
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Assignments"],
        operation_summary="Create a new assignment",
        operation_description="Create a new assignment with specified course, professor, type, time constraints, and description.",
        request_body=AssignmentCreateSerializer,
        responses={
            201: AssignmentCreateSerializer,
            400: "Bad Request - Invalid data provided",
            401: "Unauthorized - Authentication required",
            403: "Forbidden - Insufficient permissions",
        },
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Assignments"],
        operation_summary="Retrieve a specific assignment",
        operation_description="Get detailed information about a specific assignment by its ID.",
        responses={
            200: openapi.Response(
                description="Assignment details retrieved successfully",
                schema=AssignmentModelSerializer,
            ),
            404: "Not Found - Assignment not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Assignments"],
        operation_summary="Update an assignment",
        operation_description="Update an existing assignment's details including course, professor, type, time constraints, and description.",
        request_body=AssignmentModelSerializer,
        responses={
            200: openapi.Response(
                description="Assignment updated successfully",
                schema=AssignmentModelSerializer,
            ),
            400: "Bad Request - Invalid data provided",
            404: "Not Found - Assignment not found",
            401: "Unauthorized - Authentication required",
            403: "Forbidden - Insufficient permissions",
        },
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Assignments"],
        operation_summary="Partially update an assignment",
        operation_description="Update specific fields of an existing assignment.",
        request_body=AssignmentModelSerializer,
        responses={
            200: openapi.Response(
                description="Assignment partially updated successfully",
                schema=AssignmentModelSerializer,
            ),
            400: "Bad Request - Invalid data provided",
            404: "Not Found - Assignment not found",
            401: "Unauthorized - Authentication required",
            403: "Forbidden - Insufficient permissions",
        },
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Assignments"],
        operation_summary="Delete an assignment",
        operation_description="Permanently delete an assignment from the system. This action cannot be undone.",
        responses={
            204: "No Content - Assignment deleted successfully",
            404: "Not Found - Assignment not found",
            401: "Unauthorized - Authentication required",
            403: "Forbidden - Insufficient permissions",
        },
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class AssignmentAttachmentsModelViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing assignment attachments.

    This endpoint handles file attachments associated with assignments. Attachments
    can include supplementary materials, reference documents, or any files that
    need to be provided to students along with the assignment.

    **Supported Features:**
    - Upload and manage files attached to assignments
    - Associate multiple files with a single assignment
    - Retrieve attachment information and download files
    - Delete attachments when no longer needed
    """

    queryset = AssignmentAttachmentsModel.objects.all()
    serializer_class = AssignmentAttachmentsModelSerializer
    parser_classes = (MultiPartParser, FormParser)

    authentication_classes = [JWTAuthentication]

    def get_queryset(self):

        if not self.request.user.is_authenticated:
            return AssignmentAttachmentsModel.objects.none()
        user = self.request.user
        if getattr(user, "professor_profile", None):
            return AssignmentAttachmentsModel.objects.filter(
                assignment__professor=user.professor_profile
            )

        return AssignmentAttachmentsModel.objects.none()

    @swagger_auto_schema(
        tags=["Assignment Attachments"],
        operation_summary="List all assignment attachments",
        operation_description="Retrieve a list of all file attachments associated with assignments.",
        responses={
            200: openapi.Response(
                description="List of attachments retrieved successfully",
                schema=AssignmentAttachmentsModelSerializer(many=True),
            ),
            401: "Unauthorized - Authentication required",
        },
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Assignment Attachments"],
        operation_summary="Upload a new attachment",
        operation_description="Upload a new file attachment for an assignment. Supports various file formats.",
        request_body=AssignmentAttachmentsModelSerializer,
        responses={
            201: openapi.Response(
                description="Attachment uploaded successfully",
                schema=AssignmentAttachmentsModelSerializer,
            ),
            400: "Bad Request - Invalid file or data provided",
            401: "Unauthorized - Authentication required",
        },
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Assignment Attachments"],
        operation_summary="Retrieve a specific attachment",
        operation_description="Get detailed information about a specific assignment attachment by its ID.",
        responses={
            200: openapi.Response(
                description="Attachment details retrieved successfully",
                schema=AssignmentAttachmentsModelSerializer,
            ),
            404: "Not Found - Attachment not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Assignment Attachments"],
        operation_summary="Retrieve  attachments of specific assignment",
        operation_description="Get detailed information about a specific assignments attachment by its ID.",
        responses={
            200: openapi.Response(
                description="Attachment details retrieved successfully",
                schema=AssignmentAttachmentsModelSerializer,
            ),
            404: "Not Found - Attachment not found",
            401: "Unauthorized - Authentication required",
        },
    )
    @action(detail=False, methods=["GET"], url_path="get-assginment-attachments")
    def get_assginment_attachments(self, request, *args, **kwargs):
        assignment_id = request.query_params.get("assignment_id")
        if not assignment_id:
            raise serializers.ValidationError({"error": "no given assignment id"})

        objects = self.get_queryset().filter(assignment_id=assignment_id)

        return views.Response(self.serializer_class(objects, many=True).data)

    @swagger_auto_schema(
        tags=["Assignment Attachments"],
        operation_summary="Update an attachment",
        operation_description="Update an existing assignment attachment's details.",
        request_body=AssignmentAttachmentsModelSerializer,
        responses={
            200: openapi.Response(
                description="Attachment updated successfully",
                schema=AssignmentAttachmentsModelSerializer,
            ),
            400: "Bad Request - Invalid data provided",
            404: "Not Found - Attachment not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Assignment Attachments"],
        operation_summary="Partially update an attachment",
        operation_description="Update specific fields of an existing assignment attachment.",
        request_body=AssignmentAttachmentsModelSerializer,
        responses={
            200: openapi.Response(
                description="Attachment partially updated successfully",
                schema=AssignmentAttachmentsModelSerializer,
            ),
            400: "Bad Request - Invalid data provided",
            404: "Not Found - Attachment not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Assignment Attachments"],
        operation_summary="Delete an attachment",
        operation_description="Permanently delete an assignment attachment from the system.",
        responses={
            204: "No Content - Attachment deleted successfully",
            404: "Not Found - Attachment not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class AssignmentsGroupModelViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing assignment-group associations.

    This endpoint manages the relationship between assignments and student groups.
    It allows professors to assign specific assignments to particular groups of students,
    enabling targeted assessment and group-specific assignment management.

    **Key Features:**
    - Associate assignments with specific student groups
    - Manage group-specific assignment access
    - Control which groups can access which assignments
    - Enable targeted assessment strategies
    """

    queryset = AssignmentsGroupModel.objects.all()
    serializer_class = AssignmentsGroupModelSerializer
    permission_classes = [IsProfessorsGroupAssignmentOrReadOnly]
    authentication_classes = [JWTAuthentication]

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return AssignmentsGroupModel.objects.none()
        if hasattr(user, "professor_profile"):
            return AssignmentsGroupModel.objects.filter(
                assignment__professor=user.professor_profile
            )
        if hasattr(user, "universities"):
            return AssignmentsGroupModel.objects.filter(
                assignment__professor__university__user=user
            )
        if hasattr(user, "student_profile"):
            return AssignmentsGroupModel.objects.filter(
                group=user.student_profile.group
            )
        return AssignmentsGroupModel.objects.none()

    def _has_permission_to_object(self, user, instance: AssignmentsGroupModel):

        if getattr(user, "professor_profile", None):
            return user.professor_profile.groups.filter(group=instance.group).exists()
        return False

    @swagger_auto_schema(
        tags=["Assignment Groups"],
        operation_summary="List all assignment-group associations",
        operation_description="Retrieve all associations between assignments and student groups.",
        responses={
            200: openapi.Response(
                description="List of assignment-group associations retrieved successfully",
                schema=AssignmentsGroupModelSerializer(many=True),
            ),
            401: "Unauthorized - Authentication required",
        },
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Assignment Groups"],
        operation_summary="Create assignment-group association",
        operation_description="Associate an assignment with a specific student group for targeted assessment.",
        request_body=AssignmentsGroupModelSerializer,
        responses={
            201: openapi.Response(
                description="Assignment-group association created successfully",
                schema=AssignmentsGroupModelSerializer,
            ),
            400: "Bad Request - Invalid data provided",
            401: "Unauthorized - Authentication required",
        },
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Assignment Groups"],
        operation_summary="Create assignment-group association bacth",
        operation_description="Associate an assignment with a specific student group for targeted assessment. bacth",
        request_body=AssignmentsGroupModelSerializer(many=True),
        responses={
            201: openapi.Response(
                description="Assignment-group bacthassociation created successfully",
                schema=AssignmentsGroupModelSerializer(many=True),
            ),
            400: "Bad Request - Invalid data provided",
            401: "Unauthorized - Authentication required",
        },
    )
    @action(methods=["POST"], detail=False, url_path="assign-assignment-group-batch")
    def create_batch(self, request, *args, **kwargs):
        if not isinstance(request.data, list):
            return Response(
                {"error": "Request data must be a list of assignment-group pairs"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validate user is a professor (based on your previous endpoint)
        user = request.user
        if not getattr(user, "professor_profile", None):
            return Response(
                {"error": "You are not a professor"}, status=status.HTTP_403_FORBIDDEN
            )

        professor = user.professor_profile

        # Use transaction to ensure atomicity
        try:
            with transaction.atomic():
                serializer = AssignmentsGroupModelSerializer(
                    data=request.data, many=True, context={"request": request}
                )
                serializer.is_valid(raise_exception=True)
                instances = serializer.save()
                return Response(
                    data=AssignmentsGroupModelSerializer(
                        instances, many=True, context={"request": request}
                    ).data,
                    status=status.HTTP_201_CREATED,
                )
        except ValidationError as e:
            return Response({"error": str(e)}, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        tags=["Assignment Groups"],
        operation_summary="Retrieve a specific assignment-group association",
        operation_description="Get detailed information about a specific assignment-group association by its ID.",
        responses={
            200: openapi.Response(
                description="Assignment-group association details retrieved successfully",
                schema=AssignmentsGroupModelSerializer,
            ),
            404: "Not Found - Association not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Assignment Groups"],
        operation_summary="Update an assignment-group association",
        operation_description="Update an existing assignment-group association's details.",
        request_body=AssignmentsGroupModelSerializer,
        responses={
            200: openapi.Response(
                description="Assignment-group association updated successfully",
                schema=AssignmentsGroupModelSerializer,
            ),
            400: "Bad Request - Invalid data provided",
            404: "Not Found - Association not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Assignment Groups"],
        operation_summary="Partially update an assignment-group association",
        operation_description="Update specific fields of an existing assignment-group association.",
        request_body=AssignmentsGroupModelSerializer,
        responses={
            200: openapi.Response(
                description="Assignment-group association partially updated successfully",
                schema=AssignmentsGroupModelSerializer,
            ),
            400: "Bad Request - Invalid data provided",
            404: "Not Found - Association not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Assignment Groups"],
        operation_summary="Delete an assignment-group association",
        operation_description="Permanently delete an assignment-group association from the system.",
        responses={
            204: "No Content - Association deleted successfully",
            404: "Not Found - Association not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class QuestionModelViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing questions within assignments.

    This endpoint handles the creation and management of questions that are part of assignments.
    Questions can be of different types including multiple choice, open-ended, and true/false questions.

    **Question Types:**
    - `mcq`: Multiple choice questions with predefined answer options
    - `open`: Open-ended questions requiring text responses
    - `true_false`: True or false questions with boolean answers

    **Key Features:**
    - Create questions of various types for assignments
    - Manage question content and answer formats
    - Support for different assessment methodologies
    - Flexible question structure for diverse educational needs
    """

    queryset = QuestionModel.objects.all()
    serializer_class = QuestionModelSerializer
    permission_classes = [IsProfessorOrReadOnly]
    authentication_classes = [JWTAuthentication]
    filter_backends = [DjangoFilterBackend]
    filterset_class = QuestionModelFilterSet

    def get_serializer_class(self):
        if self.action == "create":
            return QuestionCreateSerializer
        return QuestionModelSerializer

    def perform_create(self, serializer):
        user = self.request.user
        professor = getattr(user, "professor_profile", None)
        # Assignment must be provided in the request data
        assignment_id = self.request.data.get("assignment")
        if not assignment_id:
            raise serializers.ValidationError("Assignment is required.")
        try:
            assignment = AssignmentModel.objects.get(
                id=assignment_id, professor=professor
            )
        except AssignmentModel.DoesNotExist:
            raise serializers.ValidationError(
                "Assignment not found or not owned by you."
            )
        serializer.save(assignment=assignment)

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return QuestionModel.objects.none()
        if hasattr(user, "professor_profile"):
            return QuestionModel.objects.filter(
                assignment__professor=user.professor_profile
            )
        if hasattr(user, "universities"):
            return QuestionModel.objects.filter(
                assignment__professor__university__user=user
            )
        if hasattr(user, "student_profile"):
            return QuestionModel.objects.filter(
                assignment__professor__university=user.student_profile.university
            )
        return QuestionModel.objects.none()

    @swagger_auto_schema(
        tags=["Questions"],
        operation_summary="List all questions",
        operation_description="Retrieve all questions from assignments, including their types and content.",
        responses={
            200: openapi.Response(
                description="List of questions retrieved successfully",
                schema=QuestionModelSerializer(many=True),
            ),
            401: "Unauthorized - Authentication required",
        },
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Questions"],
        operation_summary="Create a new question",
        operation_description="Create a new question for an assignment with specified type and content.",
        request_body=QuestionCreateSerializer,
        responses={
            201: QuestionCreateSerializer,
            400: "Bad Request - Invalid data provided",
            401: "Unauthorized - Authentication required",
        },
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Questions"],
        operation_summary="Retrieve a specific question",
        operation_description="Get detailed information about a specific question by its ID.",
        responses={
            200: openapi.Response(
                description="Question details retrieved successfully",
                schema=QuestionModelSerializer,
            ),
            404: "Not Found - Question not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Questions"],
        operation_summary="Update a question",
        operation_description="Update an existing question's details.",
        request_body=QuestionModelSerializer,
        responses={
            200: openapi.Response(
                description="Question updated successfully",
                schema=QuestionModelSerializer,
            ),
            400: "Bad Request - Invalid data provided",
            404: "Not Found - Question not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Questions"],
        operation_summary="Partially update a question",
        operation_description="Update specific fields of an existing question.",
        request_body=QuestionModelSerializer,
        responses={
            200: openapi.Response(
                description="Question partially updated successfully",
                schema=QuestionModelSerializer,
            ),
            400: "Bad Request - Invalid data provided",
            404: "Not Found - Question not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Questions"],
        operation_summary="Delete a question",
        operation_description="Permanently delete a question from the system.",
        responses={
            204: "No Content - Question deleted successfully",
            404: "Not Found - Question not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


class QuestionChoiceModelViewSet(viewsets.ModelViewSet):
    """
    ViewSet for managing multiple choice question options.

    This endpoint handles the answer choices for multiple choice questions (MCQ).
    It allows creation and management of answer options with correct/incorrect indicators.

    **Key Features:**
    - Create answer choices for multiple choice questions
    - Mark specific choices as correct or incorrect
    - Manage the complete set of options for each MCQ
    - Support for various MCQ formats and complexity levels
    """

    queryset = QuestionChoiceModel.objects.all()
    serializer_class = QuestionChoiceModelSerializer
    permission_classes = [IsProfessorOrReadOnly]
    authentication_classes = [JWTAuthentication]
    filter_backends = [DjangoFilterBackend]
    filterset_class = QuestionModelChoiceFilterSet

    def get_queryset(self):
        user = self.request.user
        if not user.is_authenticated:
            return QuestionChoiceModel.objects.none()
        if hasattr(user, "professor_profile"):
            return QuestionChoiceModel.objects.filter(
                question__assignment__professor=user.professor_profile
            )
        if hasattr(user, "universities"):
            return QuestionChoiceModel.objects.filter(
                question__assignment__professor__university__user=user
            )
        if hasattr(user, "student_profile"):
            return QuestionChoiceModel.objects.filter(
                question__assignment__professor__university=user.student_profile.university
            )
        return QuestionChoiceModel.objects.none()

    @swagger_auto_schema(
        tags=["Question Choices"],
        operation_summary="List all question choices",
        operation_description="Retrieve all answer choices for multiple choice questions.",
        responses={
            200: openapi.Response(
                description="List of question choices retrieved successfully",
                schema=QuestionChoiceModelSerializer(many=True),
            ),
            401: "Unauthorized - Authentication required",
        },
    )
    def list(self, request, *args, **kwargs):
        return super().list(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Question Choices"],
        operation_summary="Create new bacth question choices",
        operation_description="Create  new batch question choice for an assignment with specified type and content.",
        request_body=QuestionChoiceModelSerializer,
        responses={
            201: QuestionChoiceModelSerializer,
            400: "Bad Request - Invalid data provided",
            401: "Unauthorized - Authentication required",
        },
    )
    @action(detail=False, methods=["POST"], url_path=r"batch-choices")
    def bacth_question_choices(self, request, *args, **kwargs):
        data = request.data
        data_serialized = self.serializer_class(data=data, many=True)
        data_serialized.is_valid(raise_exception=True)
        with transaction.atomic():

            instances = data_serialized.save()

        return views.Response(data=self.serializer_class(instances, many=True).data)

    @swagger_auto_schema(
        tags=["Question Choices"],
        operation_summary="Create a new question choice",
        operation_description="Create a new answer choice for a multiple choice question with correct/incorrect indicator.",
        request_body=QuestionChoiceModelSerializer,
        responses={
            201: openapi.Response(
                description="Question choice created successfully",
                schema=QuestionChoiceModelSerializer,
            ),
            400: "Bad Request - Invalid data provided",
            401: "Unauthorized - Authentication required",
        },
    )
    def create(self, request, *args, **kwargs):
        return super().create(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Question Choices"],
        operation_summary="Retrieve a specific question choice",
        operation_description="Get detailed information about a specific question choice by its ID.",
        responses={
            200: openapi.Response(
                description="Question choice details retrieved successfully",
                schema=QuestionChoiceModelSerializer,
            ),
            404: "Not Found - Question choice not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def retrieve(self, request, *args, **kwargs):
        return super().retrieve(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Question Choices"],
        operation_summary="Update a question choice",
        operation_description="Update an existing question choice's details.",
        request_body=QuestionChoiceModelSerializer,
        responses={
            200: openapi.Response(
                description="Question choice updated successfully",
                schema=QuestionChoiceModelSerializer,
            ),
            400: "Bad Request - Invalid data provided",
            404: "Not Found - Question choice not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def update(self, request, *args, **kwargs):
        return super().update(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Question Choices"],
        operation_summary="Partially update a question choice",
        operation_description="Update specific fields of an existing question choice.",
        request_body=QuestionChoiceModelSerializer,
        responses={
            200: openapi.Response(
                description="Question choice partially updated successfully",
                schema=QuestionChoiceModelSerializer,
            ),
            400: "Bad Request - Invalid data provided",
            404: "Not Found - Question choice not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def partial_update(self, request, *args, **kwargs):
        return super().partial_update(request, *args, **kwargs)

    @swagger_auto_schema(
        tags=["Question Choices"],
        operation_summary="Delete a question choice",
        operation_description="Permanently delete a question choice from the system.",
        responses={
            204: "No Content - Question choice deleted successfully",
            404: "Not Found - Question choice not found",
            401: "Unauthorized - Authentication required",
        },
    )
    def destroy(self, request, *args, **kwargs):
        return super().destroy(request, *args, **kwargs)


from rest_framework import views, status
from rest_framework.response import Response
from django.db import transaction
from drf_yasg.utils import swagger_auto_schema
from drf_yasg import openapi


class QuestionBatchAPIView(views.APIView):
    authentication_classes = [JWTAuthentication]

    @swagger_auto_schema(
        tags=["Batch"],
        operation_summary="Create a batch of questions",
        request_body=BatchQuestionSerializer(many=True),
        responses={
            201: openapi.Response(
                description="Created - Returns a list of the created questions.",
                schema=BatchQuestionSerializer(many=True),
            ),
            400: "Bad Request - Invalid data provided.",
        },
    )
    def post(self, request, *args, **kwargs):
        """Create multiple questions in batch"""
        serializer = BatchQuestionSerializer(
            data=request.data, many=True, context={"request": request}
        )
        if serializer.is_valid():
            with transaction.atomic():
                serializer.save()
            return Response(
                {
                    "message": f"Successfully created {len(serializer.data)} questions",
                    "questions": serializer.data,
                },
                status=status.HTTP_201_CREATED,
            )
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    @swagger_auto_schema(
        tags=["Batch"],
        operation_summary="Update a batch of questions",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "questions": openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(
                        type=openapi.TYPE_OBJECT,
                        properties={
                            "id": openapi.Schema(
                                type=openapi.TYPE_INTEGER, description="Question ID"
                            ),
                            "type": openapi.Schema(
                                type=openapi.TYPE_STRING,
                                enum=["mcq", "open", "true_false"],
                            ),
                            "question": openapi.Schema(type=openapi.TYPE_STRING),
                            "text_answer": openapi.Schema(
                                type=openapi.TYPE_STRING, nullable=True
                            ),
                            "true_false_answer": openapi.Schema(
                                type=openapi.TYPE_BOOLEAN, nullable=True
                            ),
                            "choices": openapi.Schema(
                                type=openapi.TYPE_ARRAY,
                                items=openapi.Schema(
                                    type=openapi.TYPE_OBJECT,
                                    properties={
                                        "choice": openapi.Schema(
                                            type=openapi.TYPE_STRING
                                        ),
                                        "is_correct": openapi.Schema(
                                            type=openapi.TYPE_BOOLEAN
                                        ),
                                    },
                                ),
                                nullable=True,
                            ),
                        },
                        required=["id"],
                    ),
                )
            },
            required=["questions"],
        ),
        responses={
            200: openapi.Response(
                description="Updated - Returns a list of the updated questions.",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "message": openapi.Schema(type=openapi.TYPE_STRING),
                        "questions": openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(type=openapi.TYPE_OBJECT),
                        ),
                        "updated_count": openapi.Schema(type=openapi.TYPE_INTEGER),
                    },
                ),
            ),
            400: "Bad Request - Invalid data provided.",
            404: "Not Found - One or more questions not found.",
        },
    )
    def put(self, request, *args, **kwargs):
        """Update multiple questions in batch"""
        # questions_data = request.data.get("questions", [])
        questions_data = request.data
        if not questions_data:
            return Response(
                {"error": "No questions provided"}, status=status.HTTP_400_BAD_REQUEST
            )

        # Validate user is a professor
        user = request.user
        if not getattr(user, "professor_profile", None):
            return Response(
                {"error": "You are not a professor"}, status=status.HTTP_403_FORBIDDEN
            )

        professor = user.professor_profile
        updated_questions = []
        errors = []

        with transaction.atomic():
            for question_data in questions_data:
                question_id = question_data.get("id")
                if not question_id:
                    errors.append({"error": "Question ID is required for updates"})
                    continue

                try:
                    # Check if question exists and belongs to professor
                    question = QuestionModel.objects.select_related("assignment").get(
                        id=question_id, assignment__professor=professor
                    )

                    serializer = BatchQuestionSerializer(
                        question,
                        data=question_data,
                        partial=True,
                        context={"request": request},
                    )

                    if serializer.is_valid():
                        updated_question = serializer.save()
                        updated_questions.append(updated_question)
                    else:
                        errors.append(
                            {"question_id": question_id, "errors": serializer.errors}
                        )
                except QuestionModel.DoesNotExist:
                    errors.append(
                        {
                            "question_id": question_id,
                            "error": "Question not found or not owned by you",
                        }
                    )
                except Exception as e:
                    errors.append({"question_id": question_id, "error": str(e)})

        if errors and not updated_questions:
            return Response({"errors": errors}, status=status.HTTP_400_BAD_REQUEST)

        # Serialize updated questions for response
        response_serializer = BatchQuestionSerializer(
            updated_questions, many=True, context={"request": request}
        )

        response_data = {
            "message": f"Successfully updated {len(updated_questions)} questions",
            "questions": response_serializer.data,
            "updated_count": len(updated_questions),
        }

        if errors:
            response_data["errors"] = errors
            return Response(response_data, status=status.HTTP_207_MULTI_STATUS)

        return Response(response_data, status=status.HTTP_200_OK)

    @swagger_auto_schema(
        tags=["Batch"],
        operation_summary="Delete a batch of questions",
        request_body=openapi.Schema(
            type=openapi.TYPE_OBJECT,
            properties={
                "question_ids": openapi.Schema(
                    type=openapi.TYPE_ARRAY,
                    items=openapi.Schema(type=openapi.TYPE_INTEGER),
                    description="List of question IDs to delete",
                )
            },
            required=["question_ids"],
        ),
        responses={
            200: openapi.Response(
                description="Deleted - Returns count of deleted questions.",
                schema=openapi.Schema(
                    type=openapi.TYPE_OBJECT,
                    properties={
                        "message": openapi.Schema(type=openapi.TYPE_STRING),
                        "deleted_count": openapi.Schema(type=openapi.TYPE_INTEGER),
                        "deleted_ids": openapi.Schema(
                            type=openapi.TYPE_ARRAY,
                            items=openapi.Schema(type=openapi.TYPE_INTEGER),
                        ),
                    },
                ),
            ),
            400: "Bad Request - No question IDs provided.",
            403: "Forbidden - Not a professor.",
            404: "Not Found - Some questions not found or not owned by you.",
        },
    )
    def delete(self, request, *args, **kwargs):
        """Delete multiple questions by IDs"""
        question_ids = request.data.get("question_ids", [])

        if not question_ids:
            return Response(
                {"error": "No question IDs provided"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not isinstance(question_ids, list):
            return Response(
                {"error": "question_ids must be a list"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        # Validate user is a professor
        user = request.user
        if not getattr(user, "professor_profile", None):
            return Response(
                {"error": "You are not a professor"}, status=status.HTTP_403_FORBIDDEN
            )

        professor = user.professor_profile

        try:
            with transaction.atomic():
                # Filter questions that belong to the professor
                questions_to_delete = QuestionModel.objects.filter(
                    id__in=question_ids, assignment__professor=professor
                )

                found_ids = list(questions_to_delete.values_list("id", flat=True))
                not_found_ids = [qid for qid in question_ids if qid not in found_ids]

                deleted_count = questions_to_delete.count()

                if deleted_count == 0:
                    return Response(
                        {
                            "error": "No questions found or you don't have permission to delete them",
                            "not_found_ids": question_ids,
                        },
                        status=status.HTTP_404_NOT_FOUND,
                    )

                # Delete the questions (choices will be deleted due to CASCADE)
                questions_to_delete.delete()

                response_data = {
                    "message": f"Successfully deleted {deleted_count} questions",
                    "deleted_count": deleted_count,
                    "deleted_ids": found_ids,
                }

                if not_found_ids:
                    response_data["not_found_ids"] = not_found_ids
                    response_data[
                        "message"
                    ] += f" ({len(not_found_ids)} questions were not found or not owned by you)"
                    return Response(response_data, status=status.HTTP_207_MULTI_STATUS)

                return Response(response_data, status=status.HTTP_200_OK)

        except Exception as e:
            return Response(
                {"error": f"Error deleting questions: {str(e)}"},
                status=status.HTTP_400_BAD_REQUEST,
            )
