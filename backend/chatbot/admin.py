from django.contrib import admin

from chatbot.models import AIRequest, Conversation, Message, SourceReference


class MessageInline(admin.TabularInline):
    model = Message
    extra = 0
    fields = ("role", "status", "created_at")
    readonly_fields = fields
    can_delete = False


@admin.register(Conversation)
class ConversationAdmin(admin.ModelAdmin):
    list_display = ("title", "owner", "subject", "updated_at")
    search_fields = ("title", "owner__username")
    inlines = [MessageInline]


class SourceInline(admin.TabularInline):
    model = SourceReference
    extra = 0


@admin.register(AIRequest)
class AIRequestAdmin(admin.ModelAdmin):
    list_display = ("request_id", "user", "status", "quality_score", "is_mock", "created_at")
    list_filter = ("status", "is_mock")
    search_fields = ("request_id", "user__username")
    readonly_fields = ("review_reason",)
    inlines = [SourceInline]

    def get_fields(self, request, obj=None):
        fields = super().get_fields(request, obj)
        return [field for field in fields if field != "review_reason" or request.user.is_superuser]
