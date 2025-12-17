from rest_framework import serializers
from assignments.models import (
    AssignmentModel,
    AssignmentAttachmentsModel,
    AssignmentsGroupModel,
    QuestionModel,
    QuestionChoiceModel,
)
import os


class AssignmentAttachmentsModelSerializer(serializers.ModelSerializer):
    filename = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = AssignmentAttachmentsModel
        fields = ["id", "assignment", "attachment_file", "filename"]

    def get_filename(self, obj):
        if obj.attachment_file:
            return os.path.basename(obj.attachment_file.name)
        return "unknown"


class QuestionChoiceModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = QuestionChoiceModel
        fields = ("id", "question", "choice", "is_correct")

    def __init__(self, *args, **kwargs):
        # Get the request object from context
        request = kwargs.pop("context", {}).get("request")
        user = request.user if request else None

        # Define fields to exclude based on user type
        exclude_fields = []

        if user and not getattr(user, "student_profile", None):
            # For students: exclude sensitive professor-only fields
            exclude_fields = ["is_correct"]

        # Call super() first to initialize
        super().__init__(*args, **kwargs)

        # Remove fields dynamically
        if exclude_fields:
            for field_name in exclude_fields:
                if field_name in self.fields:
                    self.fields.pop(field_name)


class QuestionModelSerializer(serializers.ModelSerializer):
    assignment = serializers.PrimaryKeyRelatedField(read_only=True)
    choices = QuestionChoiceModelSerializer(many=True, read_only=True)

    class Meta:
        model = QuestionModel
        fields = "__all__"

    def __init__(self, *args, **kwargs):
        # Get the request object from context
        request = kwargs.pop("context", {}).get("request")
        user = request.user if request else None

        # Define fields to exclude based on user type
        exclude_fields = []

        if user and not getattr(user, "student_profile", None):
            # For students: exclude sensitive professor-only fields
            exclude_fields = ["text_answer", "true_false_answer"]

        # Call super() first to initialize
        super().__init__(*args, **kwargs)

        # Remove fields dynamically
        if exclude_fields:
            for field_name in exclude_fields:
                if field_name in self.fields:
                    self.fields.pop(field_name)


class QuestionCreateSerializer(serializers.ModelSerializer):
    assignment = serializers.PrimaryKeyRelatedField(
        queryset=AssignmentModel.objects.all(), write_only=True
    )

    class Meta:
        model = QuestionModel
        fields = "__all__"


class AssignmentCreateSerializer(serializers.ModelSerializer):
    class Meta:
        model = AssignmentModel
        exclude = ["professor"]


class AssignmentModelSerializer(serializers.ModelSerializer):
    professor = serializers.PrimaryKeyRelatedField(read_only=True)
    attachments = AssignmentAttachmentsModelSerializer(many=True, read_only=True)
    questions = QuestionModelSerializer(many=True, read_only=True)

    class Meta:
        model = AssignmentModel
        fields = "__all__"


class AssignmentsGroupModelSerializer(serializers.ModelSerializer):

    class Meta:
        model = AssignmentsGroupModel
        fields = ("id", "assignment", "group")

    def validate_group(self, group):
        request = self.context.get("request")

        if not getattr(request.user, "professor_profile", None):
            raise serializers.ValidationError(
                {"error": "only professor can assign assignment"}
            )
        if not request.user.professor_profile.groups.filter(group=group).exists():
            raise serializers.ValidationError({"error": "group is not professors"})
        return group

    def validate_assignment(self, assignment):
        request = self.context.get("request")

        if (
            not getattr(request.user, "professor_profile", None)
            and request.user.professor_profile == assignment.professor
        ):
            raise serializers.ValidationError(
                {"error": "only professor can assign assignment"}
            )
        return assignment


class BatchQuestionChoiceSerializer(serializers.ModelSerializer):

    class Meta:
        model = QuestionChoiceModel
        fields = ("id", "choice", "is_correct")


class BatchQuestionSerializer(serializers.ModelSerializer):

    choices = BatchQuestionChoiceSerializer(many=True, required=False, allow_null=True)

    class Meta:
        model = QuestionModel
        fields = (
            "id",
            "type",
            "assignment",
            "question",
            "text_answer",
            "true_false_answer",
            "choices",
        )

    def validate(self, data):

        if "request" not in self.context:
            raise serializers.ValidationError({"error": "serializer use issue"})

        user = self.context.get("request").user
        if not getattr(user, "professor_profile", None):
            raise serializers.ValidationError({"error": "you are not professor"})
        professor = user.professor_profile

        qtype = data.get("type")
        choices = data.get("choices", [])
        text_answer = data.get("text_answer")
        true_false_answer = data.get("true_false_answer")
        assignment = data.get("assignment")

        if qtype == "mcq" and not choices:
            raise serializers.ValidationError(
                {"choices": "for multiple choice question there should be choices"}
            )

        if qtype == "open" and not text_answer:
            raise serializers.ValidationError(
                {"text_answer": "for open question type there should be text answer"}
            )
        if qtype == "true_false" and not isinstance(true_false_answer, bool):
            raise serializers.ValidationError(
                {
                    "true_false_answer": "for true false question type there should be true_false_answer"
                }
            )

        try:
            if (
                isinstance(assignment, AssignmentModel)
                and assignment.professor != professor
            ):
                raise serializers.ValidationError()
            else:
                if isinstance(assignment, str):
                    AssignmentModel.objects.get(pk=assignment, professor=professor)
        except AssignmentModel.DoesNotExist:
            raise serializers.ValidationError(
                {
                    "text_answer": "assignment not associated with professor or doesnt exists"
                }
            )

        return data

    def create(self, validated_data):
        choices = validated_data.pop("choices", [])
        question = QuestionModel.objects.create(**validated_data)

        if choices:
            QuestionChoiceModel.objects.bulk_create(
                [QuestionChoiceModel(question=question, **choice) for choice in choices]
            )
        question.refresh_from_db()
        return question

    def update(self, instance, validated_data):
        choices_data = validated_data.pop("choices", None)

        # Update question fields
        instance = super().update(instance, validated_data)

        if choices_data is not None:
            # Delete and re-create choices
            instance.choices.all().delete()
            if choices_data:
                QuestionChoiceModel.objects.bulk_create(
                    [
                        QuestionChoiceModel(question=instance, **choice)
                        for choice in choices_data
                    ]
                )
        instance.refresh_from_db()
        return instance
