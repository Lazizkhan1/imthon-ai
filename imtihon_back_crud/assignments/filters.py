from django_filters.rest_framework import filters, FilterSet


from assignments.models import AssignmentModel, QuestionModel, QuestionChoiceModel


class AssignmentModelFilterSet(FilterSet):
    group = filters.CharFilter(field_name="groups__group__id", lookup_expr="exact")

    class Meta:
        model = AssignmentModel
        fields = ("course", "professor", "type", "group")


class QuestionModelFilterSet(FilterSet):

    class Meta:
        model = QuestionModel
        fields = ("assignment", "type")


class QuestionModelChoiceFilterSet(FilterSet):

    class Meta:
        model = QuestionChoiceModel
        fields = ("question", "is_correct")
