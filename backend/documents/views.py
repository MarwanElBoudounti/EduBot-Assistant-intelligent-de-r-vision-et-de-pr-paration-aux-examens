from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.exceptions import PermissionDenied, ValidationError
from django.http import FileResponse, Http404
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from core.access import is_admin, is_teacher
from documents.forms import AssignmentForm, UploadForm
from documents.models import Document, Subject, TeacherSubject
from documents.services import absolute_path, can_read_document, store_upload


@login_required
def library(request):
    query = request.GET.get("q", "").strip()[:120]
    subject_slug = request.GET.get("subject", "")
    documents = Document.objects.select_related("subject")
    if not is_admin(request.user) and not is_teacher(request.user):
        documents = documents.filter(status=Document.Status.INDEXED)
    if query:
        documents = documents.filter(original_filename__icontains=query)
    if subject_slug:
        documents = documents.filter(subject__slug=subject_slug)
    return render(
        request,
        "documents/library.html",
        {
            "documents": documents,
            "subjects": Subject.objects.all(),
            "query": query,
            "subject_slug": subject_slug,
            "can_upload": is_admin(request.user) or is_teacher(request.user),
        },
    )


@login_required
def detail(request, document_id):
    document = get_object_or_404(Document.objects.select_related("subject", "uploaded_by"), pk=document_id)
    if not can_read_document(request.user, document):
        raise PermissionDenied
    return render(request, "documents/detail.html", {"document": document})


@login_required
def file_view(request, document_id):
    document = get_object_or_404(Document, pk=document_id)
    if not can_read_document(request.user, document):
        raise PermissionDenied
    try:
        path = absolute_path(document)
    except FileNotFoundError as exc:
        raise Http404("Fichier introuvable.") from exc
    return FileResponse(path.open("rb"), content_type="application/pdf", filename=document.original_filename)


@login_required
def upload(request):
    if not (is_admin(request.user) or is_teacher(request.user)):
        raise PermissionDenied
    form = UploadForm(request.POST or None, request.FILES or None)
    if request.method == "POST" and form.is_valid():
        try:
            document = store_upload(
                upload=form.cleaned_data["pdf"],
                subject=form.cleaned_data["subject"],
                user=request.user,
            )
        except ValidationError as exc:
            form.add_error("pdf", exc.messages[0] if getattr(exc, "messages", None) else "PDF refusé.")
        else:
            messages.success(request, "PDF enregistré.")
            return redirect("documents:detail", document_id=document.id)
    return render(request, "documents/upload.html", {"form": form})


@login_required
def assignments(request):
    if not is_admin(request.user):
        raise PermissionDenied
    form = AssignmentForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        teacher = form.cleaned_data["teacher"]
        TeacherSubject.objects.filter(teacher=teacher).exclude(
            subject__in=form.cleaned_data["subjects"]
        ).delete()
        for subject in form.cleaned_data["subjects"]:
            TeacherSubject.objects.get_or_create(teacher=teacher, subject=subject)
        messages.success(request, "Matières de l'enseignant mises à jour.")
        return redirect("documents:assignments")
    rows = TeacherSubject.objects.select_related("teacher", "subject")
    return render(request, "documents/assignments.html", {"form": form, "rows": rows})


@login_required
@require_POST
def remove_assignment(request, assignment_id):
    if not is_admin(request.user):
        raise PermissionDenied
    assignment = get_object_or_404(TeacherSubject, pk=assignment_id)
    assignment.delete()
    return redirect("documents:assignments")
