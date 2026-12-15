from django.contrib import admin

from learning.models import Exercise, MockExam, Quiz, QuizAttempt, RevisionPlan, RevisionSheet


@admin.register(Quiz)
class QuizAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "subject", "status", "is_mock", "created_at")
    list_filter = ("status", "difficulty")


@admin.register(QuizAttempt)
class QuizAttemptAdmin(admin.ModelAdmin):
    list_display = ("quiz", "user", "score", "max_score", "created_at")


@admin.register(MockExam)
class MockExamAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "status", "score", "created_at")


@admin.register(RevisionSheet)
class RevisionSheetAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "subject", "status", "created_at")


@admin.register(Exercise)
class ExerciseAdmin(admin.ModelAdmin):
    list_display = ("owner", "level", "status", "created_at")


@admin.register(RevisionPlan)
class RevisionPlanAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "exam_date", "priority", "status")
    list_filter = ("priority", "status")
