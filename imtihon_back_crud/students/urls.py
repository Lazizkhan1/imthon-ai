from django.urls import path
from rest_framework.routers import DefaultRouter
from .views import (
    StudentViewSet,
    CheatingEvidenceView,
    VerificationStudentFace,
    StudentProgressModelViewset,
)

router = DefaultRouter()
router.register(r"", StudentViewSet, basename="student")

router.register(r"progress", StudentProgressModelViewset, basename="progress")
router.register(r"evidence", CheatingEvidenceView, basename="evidence")
router.register(r"verification", VerificationStudentFace, basename="verification")

urlpatterns = router.urls
