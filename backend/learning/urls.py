from django.urls import path

from learning import views

app_name = "learning"

urlpatterns = [
    path("quizzes/", views.quiz_list, name="quiz_list"),
    path("quizzes/new/", views.quiz_create, name="quiz_create"),
    path("quizzes/<uuid:quiz_id>/", views.quiz_detail, name="quiz_detail"),
    path("quizzes/<uuid:quiz_id>/start/", views.quiz_start, name="quiz_start"),
    path("quizzes/<uuid:quiz_id>/submit/", views.quiz_submit, name="quiz_submit"),
    path("exams/", views.exam_list, name="exam_list"),
    path("exams/new/", views.exam_create, name="exam_create"),
    path("exams/<uuid:exam_id>/", views.exam_detail, name="exam_detail"),
    path("exams/<uuid:exam_id>/start/", views.exam_start, name="exam_start"),
    path("exams/<uuid:exam_id>/submit/", views.exam_submit, name="exam_submit"),
    path("sheets/", views.sheet_list, name="sheet_list"),
    path("sheets/new/", views.sheet_create, name="sheet_create"),
    path("sheets/<uuid:sheet_id>/", views.sheet_detail, name="sheet_detail"),
    path("sheets/<uuid:sheet_id>/export/", views.sheet_export, name="sheet_export"),
    path("exercises/", views.exercise_list, name="exercise_list"),
    path("exercises/new/", views.exercise_create, name="exercise_create"),
    path("exercises/<uuid:exercise_id>/", views.exercise_detail, name="exercise_detail"),
    path("results/", views.results, name="results"),
    path("plans/", views.plan_list, name="plan_list"),
    path("plans/new/", views.plan_create, name="plan_create"),
    path("plans/<uuid:plan_id>/", views.plan_detail, name="plan_detail"),
    path("plans/<uuid:plan_id>/edit/", views.plan_edit, name="plan_edit"),
    path("plans/<uuid:plan_id>/suggest/", views.plan_suggest, name="plan_suggest"),
    path("plans/<uuid:plan_id>/delete/", views.plan_delete, name="plan_delete"),
]
