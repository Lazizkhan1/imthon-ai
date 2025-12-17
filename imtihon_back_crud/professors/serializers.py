from rest_framework import serializers
from professors.models import (
    ProfessorProfileModel,
    ProfessorsSubjectModel,
    ProfessorGroupModel,
)


class ProfessorProfileModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProfessorProfileModel
        fields = "__all__"


class ProfessorsSubjectModelSerializer(serializers.ModelSerializer):
    class Meta:
        model = ProfessorsSubjectModel
        fields = "__all__"


class ProfessorGroupModelSerializer(serializers.ModelSerializer):
    group_name = serializers.CharField(source="group.name", read_only=True)

    class Meta:
        model = ProfessorGroupModel
        fields = ["id", "group_name", "group", "professor"]
