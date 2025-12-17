from rest_framework import serializers
from course.models import (
    CourseModel,
    CourseSectionModel,
    CourseLessonModel,
    CourseAttachmentsModel,
)
import os


class CourseLessonModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = CourseLessonModel
        fields = ["id", "section", "name", "text", "video", "image"]

    def validate_section(self, section):
        user = self.context["request"].user

        if hasattr(user, "student_profile"):
            university = user.student_profile.university

        elif hasattr(user, "professor_profile"):
            professor_profile = user.professor_profile
            if not section.course.professors.filter(
                professor=professor_profile
            ).exists():
                raise serializers.ValidationError(
                    "You can only assign sections from your own courses."
                )
            return section
        elif hasattr(user, "university"):
            university = user.university

        else:
            raise serializers.ValidationError(
                "User is not associated with a university."
            )

        if section.course.university != university:
            raise serializers.ValidationError(
                "You can only assign sections from your own university."
            )

        return section


class CourseSectionModelSerializer(serializers.ModelSerializer):
    lessons = CourseLessonModelSerializer(read_only=True, many=True)
    number_of_lessons = serializers.SerializerMethodField(read_only=True)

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

    def get_number_of_lessons(self, obj):
        annotated = getattr(obj, "number_of_lessons", None)
        if annotated is not None:
            return annotated

        return obj.lessons.all().count()

    def validate_course(self, course):
        user = self.context["request"].user

        if hasattr(user, "student_profile"):
            university = user.student_profile.university

        elif hasattr(user, "professor_profile"):
            professor_profile = user.professor_profile
            if not course.professors.filter(professor=professor_profile).exists():
                raise serializers.ValidationError(
                    "You can only assign sections from your own courses."
                )
            return course
        elif hasattr(user, "university"):
            university = user.university

        else:
            raise serializers.ValidationError(
                "User is not associated with a university."
            )

        if course.university != university:
            raise serializers.ValidationError(
                "You can only assign courses from your own university."
            )

        return course


class CourseAttachmentModelSerializer(serializers.ModelSerializer):
    filename = serializers.SerializerMethodField(read_only=True)

    class Meta:
        model = CourseAttachmentsModel
        fields = ["id", "course", "attachment_file", "filename"]

    def get_filename(self, obj):
        if obj.attachment_file:
            return os.path.basename(obj.attachment_file.name)
        return "unknown"

    def validate_course(self, course):
        user = self.context["request"].user

        if hasattr(user, "student_profile"):
            university = user.student_profile.university

        elif hasattr(user, "professor_profile"):
            professor_profile = user.professor_profile
            if not course.professors.filter(professor=professor_profile).exists():
                raise serializers.ValidationError(
                    "You can only assign sections from your own courses."
                )
            return course
        elif hasattr(user, "university"):
            university = user.university

        else:
            raise serializers.ValidationError(
                "User is not associated with a university."
            )

        if course.university != university:
            raise serializers.ValidationError(
                "You can only assign courses from your own university."
            )

        return course


class CourseModelSerializer(serializers.ModelSerializer):
    course_attachments = CourseAttachmentModelSerializer(many=True, read_only=True)
    number_of_lessons = serializers.SerializerMethodField(read_only=True)
    groups = serializers.SerializerMethodField(read_only=True)
    number_of_assignments = serializers.SerializerMethodField(read_only=True)

    def get_number_of_assignments(self, obj):
        if "request" in self.context:
            user = self.context["request"].user

            if hasattr(user, "student_profile"):
                student = user.student_profile
                return student.group.assignment_groups.filter(
                    assignment__course=obj
                ).count()
        return obj.assignments.all().count()

    class Meta:
        model = CourseModel
        fields = [
            "id",
            "intro_image",
            "name",
            "description",
            "number_of_lessons",
            "groups",
            "number_of_assignments",
            "course_attachments",
        ]

    def validate_subject(self, subject):
        user = self.context["request"].user

        if hasattr(user, "student_profile"):
            university = user.student_profile.university

        elif hasattr(user, "professor_profile"):
            professor_profile = user.professor_profile
            if not subject.professors.filter(professor=professor_profile).exists():
                raise serializers.ValidationError(
                    "You can only assign sections from your own courses."
                )

            return subject
        elif hasattr(user, "university"):
            university = user.university

        else:
            raise serializers.ValidationError(
                "User is not associated with a university."
            )

        if subject.university != university:
            raise serializers.ValidationError(
                "You can only assign subjects from your own university."
            )

        return subject

    def get_groups(self, obj):
        group_names = {
            student_course.student.group.name
            for student_course in obj.student_courses.all()
        }

        return group_names

    def get_number_of_lessons(self, obj):
        annotated = getattr(obj, "number_of_lessons", None)
        if annotated is not None:
            return annotated

        return CourseLessonModel.objects.filter(section__course_id=obj.id).count()
