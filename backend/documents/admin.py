from django.contrib import admin

from documents.models import Document, Subject, TeacherSubject


@admin.register(Subject)
class SubjectAdmin(admin.ModelAdmin):
    list_display = ("name", "slug")
    prepopulated_fields = {"slug": ("name",)}
    search_fields = ("name",)


@admin.register(Document)
class DocumentAdmin(admin.ModelAdmin):
    list_display = ("original_filename", "subject", "status", "size_bytes", "created_at")
    list_filter = ("status", "storage_kind", "subject")
    search_fields = ("original_filename", "sha256")
    readonly_fields = ("sha256", "qdrant_document_id")


@admin.register(TeacherSubject)
class TeacherSubjectAdmin(admin.ModelAdmin):
    list_display = ("teacher", "subject")
    list_filter = ("subject",)
