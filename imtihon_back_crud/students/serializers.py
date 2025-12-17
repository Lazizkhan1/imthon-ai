from rest_framework import serializers
from students.models import (
    StudentProfileModel,
    StudentCourseProgressModel,
    StudentAnswerModel,
    StudentCourseModel,
    StudentSessionModel,
    StudentTimetableModel,
    StudentTimeTablesubjectModel,
    CheatingEvidenceModel,
)
from course.models import CourseLessonModel, CourseSectionModel

from professors.models import ProfessorProfileModel
from professors.serializers import ProfessorProfileModelSerializer
from course.serializers import CourseModelSerializer, CourseLessonModelSerializer
from assignments.serializers import AssignmentModelSerializer


class StudentProfileSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentProfileModel
        fields = [
            "id",
            "user",
            "student_id_number",
            "image_url",
            "first_name",
            "second_name",
            "third_name",
            "full_name",
            "short_name",
            "birth_date",
            "passport_pin",
            "passport_number",
            "email",
            "phone",
            "group",
            "face_verification",
            "gender_code",
            "gender_name",
            "university",
            "department",
            "year_of_study",
        ]


class StudentProfileModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentProfileModel
        fields = "__all__"


class StudentCourseModelSerializer(serializers.ModelSerializer):
    course = CourseModelSerializer()

    class Meta:
        model = StudentCourseModel
        fields = [
            "id",
            "course",
            "student",
            "start_time",
            "end_time",
            "is_completed",
            "grade",
        ]
        read_only_fields = [
            "student",
            "is_completed",
            "grade",
            "start_time",
            "end_time",
        ]

    def validate_course(self, course):
        user = self.context["request"].user
        if not hasattr(user, "student_profile"):
            raise serializers.ValidationError("user is not a student")

        university = user.student_profile.university

        if course.subject.university != university:
            raise serializers.ValidationError("Student cannot attend other's courses")

        return course


class StudentCourseSectionProgressModelSerializer(serializers.ModelSerializer):
    number_of_lessons = serializers.SerializerMethodField(read_only=True)
    lessons = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = CourseSectionModel
        fields = [
            "id",
            "course",
            "name",
            "description",
            "intro_video",
            "intro_image",
            "number_of_lessons",
            "lessons",
        ]

    def get_lessons(self, obj):
        request = self.context.get("request")
        if not request:
            raise serializers.ValidationError(
                {"error": "request was not provided to serializer class"}
            )

        if not getattr(request.user, "student_profile", None):
            raise serializers.ValidationError({"error": "user is not student"})
        lessons = CourseLessonModel.objects.filter(section=obj)
        data = []
        for lesson in lessons:
            lesson_serialized = CourseLessonModelSerializer(instance=lesson).data
            progress = StudentCourseProgressModel.objects.filter(lesson=lesson).first()
            if progress:
                lesson_serialized["progress"] = StudentCourseProgressModelSerializer(
                    instance=progress
                )
            data.append(lesson_serialized)

        return data

    def get_number_of_lessons(self, obj):
        annotated = getattr(obj, "number_of_lessons", None)
        if annotated is not None:
            return annotated

        return obj.lessons.all().count()


class StudentCourseProgressModelSerializer(serializers.ModelSerializer):

    class Meta:
        model = StudentCourseProgressModel
        fields = ["id", "student_course", "started_time", "lesson", "is_completed"]
        read_only_fields = ["student_course"]

    def validate_lesson(self, lesson):
        user = self.context["request"].user
        if not hasattr(user, "student_profile"):
            raise serializers.ValidationError("User is not a student")

        # Automatically find or create the student_course
        try:
            student_course = StudentCourseModel.objects.get(
                student=user.student_profile, course=lesson.section.course
            )
            return lesson
        except StudentCourseModel.DoesNotExist:
            raise serializers.ValidationError("Student is not enrolled in this course")

    def create(self, validated_data):
        user = self.context["request"].user
        lesson = validated_data["lesson"]

        # Get or create student_course automatically
        student_course, created = StudentCourseModel.objects.get_or_create(
            student=user.student_profile,
            course=lesson.section.course,
            defaults={"is_completed": False, "grade": None},
        )

        validated_data["student_course"] = student_course
        return super().create(validated_data)


class StudentSessionModelSerializer(serializers.ModelSerializer):
    student = StudentProfileSerializer(read_only=True)
    assignment = AssignmentModelSerializer(read_only=True)

    class Meta:
        model = StudentSessionModel
        fields = (
            "id",
            "student",
            "assignment",
            "start_time",
            "end_time",
            "cheating_score",
            "grade",
            "is_live",
        )

    def __init__(self, *args, **kwargs):
        remove_fields = kwargs.pop("remove_fields", [])
        super().__init__(*args, **kwargs)
        for field in remove_fields:
            self.fields.pop(field, None)


class StudentSessionStartModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentSessionModel
        fields = ["id", "assignment", "student"]
        read_only_fields = ["student"]


class CheatingEvidenceModelSerializer(serializers.ModelSerializer):
    evidence_file = serializers.FileField(required=True)
    session = StudentSessionModelSerializer(read_only=True)

    class Meta:
        model = CheatingEvidenceModel
        fields = ["id", "evidence_file", "type", "session", "created_at"]


class CheatingEvidenceModelCreateSerializer(serializers.ModelSerializer):
    evidence_file = serializers.FileField(required=True)

    class Meta:
        model = CheatingEvidenceModel
        fields = ["id", "evidence_file", "type", "session", "created_at"]


class StudentAnswerModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = StudentAnswerModel
        fields = "__all__"

    def validate(self, data):
        request = self.context.get("request")
        session = data.get("session")

        if request and session:
            if session.student != request.user.student_profile:
                raise serializers.ValidationError(
                    "You do not have permission to submit an answer for this session."
                )

        if session.end_time is not None:
            raise serializers.ValidationError(
                "This session has already ended. You cannot submit answers."
            )
        # You can also call the earlier question-type validation here
        question = data.get("question")
        if question:
            qtype = question.type  # e.g. "text", "multiple_choice", etc.
            ta = data.get("text_answer")
            ch = data.get("choice")
            tf = data.get("true_false_answer")

            if qtype == "open":
                if not ta or ch or tf is not None:
                    raise serializers.ValidationError(
                        "Invalid answer for text question."
                    )
            elif qtype == "mcq":
                if not ch or ta or tf is not None:
                    raise serializers.ValidationError(
                        "Invalid answer for multiple choice question."
                    )
            elif qtype == "true_false":
                if tf is None or ta or ch:
                    raise serializers.ValidationError(
                        "Invalid answer for true/false question."
                    )

        return data


class StudentTimeTablesubjectModelSerializer(serializers.ModelSerializer):
    subject = CourseModelSerializer(read_only=True)
    professor = ProfessorProfileModelSerializer(read_only=True)

    class Meta:
        model = StudentTimeTablesubjectModel
        fields = (
            "id",
            "timetable",
            "subject",
            "professor",
            "day",
            "start_time",
            "end_time",
            "room",
        )


class StudentTimetableModelSerializer(serializers.ModelSerializer):
    subjects = StudentTimeTablesubjectModelSerializer(many=True, read_only=True)

    class Meta:
        model = StudentTimetableModel
        fields = "__all__"
