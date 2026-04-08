from django.urls import path

from . import views

app_name = "assessments"

urlpatterns = [
    path("", views.assessment_index_view, name="index"),
    path("report/<str:report_name>/", views.assessment_report_detail_view, name="detail"),
]

