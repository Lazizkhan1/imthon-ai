from rest_framework import serializers


# Serializers for Swagger documentation
class StudentProgressSerializer(serializers.Serializer):
    student_id = serializers.IntegerField()
    student_name = serializers.CharField()
    student_id_number = serializers.CharField()
    completed_lessons = serializers.IntegerField()
    progress_percentage = serializers.FloatField()


class CourseProgressSerializer(serializers.Serializer):
    course_id = serializers.IntegerField()
    course_name = serializers.CharField()
    course_code = serializers.CharField()
    total_lessons = serializers.IntegerField()
    group_avg_percentage = serializers.FloatField()
    student_count = serializers.IntegerField()
    students = StudentProgressSerializer(many=True)


class GroupStatisticsSerializer(serializers.Serializer):
    group_id = serializers.IntegerField()
    group_name = serializers.CharField()
    total_students = serializers.IntegerField()
    courses = CourseProgressSerializer(many=True)


class GroupStatisticsResponseSerializer(serializers.Serializer):
    professor_name = serializers.CharField()
    group_statistics = GroupStatisticsSerializer(many=True)


class StudentCourseStatsSerializer(serializers.Serializer):
    course_id = serializers.IntegerField()
    course_name = serializers.CharField()
    course_code = serializers.CharField()
    total_lessons = serializers.IntegerField()
    completed_lessons = serializers.IntegerField()
    progress_percentage = serializers.FloatField()
    is_course_completed = serializers.BooleanField()
    grade = serializers.IntegerField(allow_null=True)


class StudentStatisticsSerializer(serializers.Serializer):
    student_id = serializers.IntegerField()
    student_name = serializers.CharField()
    student_id_number = serializers.CharField()
    group_name = serializers.CharField()
    total_courses = serializers.IntegerField()
    completed_courses = serializers.IntegerField()
    overall_progress_percentage = serializers.FloatField()
    courses = StudentCourseStatsSerializer(many=True)


class StudentStatisticsResponseSerializer(serializers.Serializer):
    student_statistics = StudentStatisticsSerializer(many=True)


class CourseStudentProgressSerializer(serializers.Serializer):
    student_id = serializers.IntegerField()
    student_name = serializers.CharField()
    progress_percentage = serializers.FloatField()
    completed_lessons = serializers.IntegerField()


class CourseStatisticsSerializer(serializers.Serializer):
    course_id = serializers.IntegerField()
    course_name = serializers.CharField()
    course_code = serializers.CharField()
    total_lessons = serializers.IntegerField()
    total_students = serializers.IntegerField()
    course_avg_percentage = serializers.FloatField()
    students = CourseStudentProgressSerializer(many=True)


class CourseStatisticsResponseSerializer(serializers.Serializer):
    professor_name = serializers.CharField()
    course_statistics = CourseStatisticsSerializer(many=True)
