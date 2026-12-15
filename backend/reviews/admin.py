from django.contrib import admin

from reviews.models import HumanReview


@admin.register(HumanReview)
class HumanReviewAdmin(admin.ModelAdmin):
    list_display = ("ai_request", "status", "human_decision", "reviewed_at")
    list_filter = ("status",)
    readonly_fields = ("human_decision", "reviewed_at", "poll_note")
