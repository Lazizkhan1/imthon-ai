from django.urls import path, include
from rest_framework.routers import DefaultRouter
from .views import ProfessorViewsets

router = DefaultRouter()
router.register(r"professor", ProfessorViewsets)

urlpatterns = [
    path("", include(router.urls)),
]
