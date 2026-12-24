from django.contrib import admin
from django.db import connection
from django.urls import path
from rest_framework.decorators import api_view, authentication_classes, permission_classes
from rest_framework.permissions import AllowAny
from rest_framework.response import Response

from .views import JobCreateView, JobDetailView


@api_view(["GET"])
@authentication_classes([])
@permission_classes([AllowAny])
def health_check(request):
    with connection.cursor() as cursor:
        cursor.execute("SELECT 1;")
    return Response({"status": "ok", "database": "connected"})


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/health/", health_check, name="health-check"),
    path("api/jobs/", JobCreateView.as_view(), name="job-create"),
    path("api/jobs/<uuid:job_id>/", JobDetailView.as_view(), name="job-detail"),
]
