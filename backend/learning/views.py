from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.views.decorators.http import require_http_methods, require_POST

from learning.forms import ExamForm, ExerciseForm, PlanForm, QuizForm, SheetForm
from learning.models import Exercise, MockExam, Quiz, QuizAttempt, RevisionPlan, RevisionSheet
from learning.services import (
    apply_exam,
    apply_exercise,
    apply_plan,
    apply_quiz,
    apply_sheet,
    exam_is_expired,
    generate_exam,
    generate_exercise,
    generate_quiz,
    generate_sheet,
    grade_questions,
    suggest_plan,
)
from services.markdown import render_markdown


def _scenario(request):
    return request.POST.get("mock_scenario") or "answered"


@login_required
def quiz_list(request):
    return render(request, "learning/quiz_list.html", {"quizzes": Quiz.objects.filter(owner=request.user)})


@login_required
@require_http_methods(["GET", "POST"])
def quiz_create(request):
    form = QuizForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        quiz = generate_quiz(
            user=request.user,
            subject=form.cleaned_data["subject"],
            difficulty=form.cleaned_data["difficulty"],
            question_count=form.cleaned_data["question_count"],
            request_human_review=form.cleaned_data["request_human_review"],
            mock_scenario=_scenario(request),
        )
        return redirect("learning:quiz_detail", quiz_id=quiz.id)
    return render(request, "learning/quiz_form.html", {"form": form})


@login_required
def quiz_detail(request, quiz_id):
    quiz = get_object_or_404(Quiz.objects.select_related("ai_request", "subject"), pk=quiz_id, owner=request.user)
    apply_quiz(quiz)
    quiz.refresh_from_db()
    reveal = quiz.attempts.exists()
    questions = list(quiz.questions.all()) if quiz.started_at or reveal else []
    return render(
        request,
        "learning/quiz_detail.html",
        {"quiz": quiz, "questions": questions, "reveal": reveal},
    )


@login_required
@require_POST
def quiz_start(request, quiz_id):
    quiz = get_object_or_404(Quiz, pk=quiz_id, owner=request.user, status="ready")
    if quiz.started_at is None:
        quiz.started_at = timezone.now()
        quiz.save(update_fields=["started_at"])
    return redirect("learning:quiz_detail", quiz_id=quiz.id)


@login_required
@require_POST
def quiz_submit(request, quiz_id):
    quiz = get_object_or_404(Quiz.objects.prefetch_related("questions"), pk=quiz_id, owner=request.user)
    if quiz.status != "ready" or quiz.started_at is None:
        raise Http404
    score, max_score, answers = grade_questions(quiz.questions.all(), request.POST)
    QuizAttempt.objects.create(quiz=quiz, user=request.user, score=score, max_score=max_score, answers=answers)
    messages.success(request, "Tentative enregistrée.")
    return redirect("learning:quiz_detail", quiz_id=quiz.id)


@login_required
def exam_list(request):
    return render(request, "learning/exam_list.html", {"exams": MockExam.objects.filter(owner=request.user)})


@login_required
@require_http_methods(["GET", "POST"])
def exam_create(request):
    form = ExamForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        exam = generate_exam(
            user=request.user,
            subjects=list(form.cleaned_data["subjects"]),
            difficulty=form.cleaned_data["difficulty"],
            duration_minutes=form.cleaned_data["duration_minutes"],
            question_count=form.cleaned_data["question_count"],
            request_human_review=form.cleaned_data["request_human_review"],
            mock_scenario=_scenario(request),
        )
        return redirect("learning:exam_detail", exam_id=exam.id)
    return render(request, "learning/exam_form.html", {"form": form})


@login_required
def exam_detail(request, exam_id):
    exam = get_object_or_404(
        MockExam.objects.select_related("ai_request").prefetch_related("subjects"),
        pk=exam_id,
        owner=request.user,
    )
    apply_exam(exam)
    exam.refresh_from_db()
    deadline = None
    if exam.started_at and exam.submitted_at is None:
        deadline = exam.started_at + timezone.timedelta(minutes=exam.duration_minutes)
    return render(request, "learning/exam_detail.html", {"exam": exam, "deadline": deadline})


@login_required
@require_POST
def exam_start(request, exam_id):
    exam = get_object_or_404(MockExam, pk=exam_id, owner=request.user, status="ready")
    if exam.started_at is None:
        exam.started_at = timezone.now()
        exam.save(update_fields=["started_at"])
    return redirect("learning:exam_detail", exam_id=exam.id)


@login_required
@require_POST
def exam_submit(request, exam_id):
    exam = get_object_or_404(MockExam.objects.prefetch_related("questions"), pk=exam_id, owner=request.user)
    if exam.status != "ready" or exam.submitted_at is not None:
        raise Http404
    score, max_score, answers = grade_questions(exam.questions.all(), request.POST)
    exam.score = score
    exam.max_score = max_score
    exam.answers = answers
    exam.submitted_at = timezone.now()
    exam.timed_out = exam_is_expired(exam)
    exam.save(update_fields=["score", "max_score", "answers", "submitted_at", "timed_out"])
    return redirect("learning:exam_detail", exam_id=exam.id)


@login_required
def sheet_list(request):
    sheets = RevisionSheet.objects.filter(owner=request.user).select_related("subject")
    return render(request, "learning/sheet_list.html", {"sheets": sheets})


@login_required
@require_http_methods(["GET", "POST"])
def sheet_create(request):
    form = SheetForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        sheet = generate_sheet(
            user=request.user,
            subject=form.cleaned_data["subject"],
            request_human_review=form.cleaned_data["request_human_review"],
            mock_scenario=_scenario(request),
        )
        return redirect("learning:sheet_detail", sheet_id=sheet.id)
    return render(request, "learning/sheet_form.html", {"form": form})


@login_required
def sheet_detail(request, sheet_id):
    sheet = get_object_or_404(RevisionSheet.objects.select_related("subject", "ai_request"), pk=sheet_id, owner=request.user)
    apply_sheet(sheet)
    sheet.refresh_from_db()
    return render(
        request,
        "learning/sheet_detail.html",
        {"sheet": sheet, "html": render_markdown(sheet.content) if sheet.status == "ready" else ""},
    )


@login_required
def sheet_export(request, sheet_id):
    sheet = get_object_or_404(RevisionSheet, pk=sheet_id, owner=request.user, status="ready")
    response = HttpResponse(sheet.content, content_type="text/markdown; charset=utf-8")
    response["Content-Disposition"] = 'attachment; filename="fiche-edubot.md"'
    return response


@login_required
def exercise_list(request):
    return render(request, "learning/exercise_list.html", {"exercises": Exercise.objects.filter(owner=request.user)})


@login_required
@require_http_methods(["GET", "POST"])
def exercise_create(request):
    form = ExerciseForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        exercise = generate_exercise(
            user=request.user,
            subject=form.cleaned_data["subject"],
            statement=form.cleaned_data["statement"],
            level=form.cleaned_data["level"],
            request_human_review=form.cleaned_data["request_human_review"],
            mock_scenario=_scenario(request),
        )
        return redirect("learning:exercise_detail", exercise_id=exercise.id)
    return render(request, "learning/exercise_form.html", {"form": form})


@login_required
def exercise_detail(request, exercise_id):
    exercise = get_object_or_404(Exercise, pk=exercise_id, owner=request.user)
    apply_exercise(exercise)
    exercise.refresh_from_db()
    html = render_markdown(exercise.solution) if exercise.status == "ready" else ""
    return render(request, "learning/exercise_detail.html", {"exercise": exercise, "html": html})


@login_required
def results(request):
    attempts = QuizAttempt.objects.filter(user=request.user).select_related("quiz", "quiz__subject")
    exams = MockExam.objects.filter(owner=request.user, submitted_at__isnull=False)
    return render(request, "learning/results.html", {"attempts": attempts, "exams": exams})


def _save_plan(plan: RevisionPlan, form: PlanForm) -> None:
    plan.title = form.cleaned_data["title"]
    plan.subject = form.cleaned_data["subject"]
    plan.exam_date = form.cleaned_data["exam_date"]
    plan.priority = form.cleaned_data["priority"]
    plan.availability = form.cleaned_data["availability"]
    plan.notes = form.cleaned_data["notes"]
    plan.suggestion = ""
    plan.status = "saved"
    plan.safe_message = ""
    plan.ai_request = None
    plan.is_mock = False
    plan.save()


@login_required
def plan_list(request):
    plans = RevisionPlan.objects.filter(owner=request.user).select_related("subject")
    return render(request, "learning/plan_list.html", {"plans": plans})


@login_required
@require_http_methods(["GET", "POST"])
def plan_create(request):
    form = PlanForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        plan = RevisionPlan(owner=request.user, status="saved")
        _save_plan(plan, form)
        return redirect("learning:plan_detail", plan_id=plan.id)
    return render(request, "learning/plan_form.html", {"form": form, "editing": False})


@login_required
def plan_detail(request, plan_id):
    plan = get_object_or_404(RevisionPlan.objects.select_related("subject", "ai_request"), pk=plan_id, owner=request.user)
    if plan.ai_request_id:
        apply_plan(plan)
        plan.refresh_from_db()
    html = render_markdown(plan.suggestion) if plan.status == "ready" else ""
    return render(request, "learning/plan_detail.html", {"plan": plan, "html": html})


@login_required
@require_http_methods(["GET", "POST"])
def plan_edit(request, plan_id):
    plan = get_object_or_404(RevisionPlan, pk=plan_id, owner=request.user)
    form = PlanForm(
        request.POST or None,
        initial={
            "title": plan.title,
            "subject": plan.subject_id,
            "exam_date": plan.exam_date,
            "priority": plan.priority,
            "availability": plan.availability,
            "notes": plan.notes,
        },
    )
    if request.method == "POST" and form.is_valid():
        _save_plan(plan, form)
        return redirect("learning:plan_detail", plan_id=plan.id)
    return render(request, "learning/plan_form.html", {"form": form, "editing": True, "plan": plan})


@login_required
@require_POST
def plan_suggest(request, plan_id):
    plan = get_object_or_404(RevisionPlan, pk=plan_id, owner=request.user)
    suggest_plan(
        plan,
        request_human_review=request.POST.get("request_human_review") == "true",
        mock_scenario=_scenario(request),
    )
    return redirect("learning:plan_detail", plan_id=plan.id)


@login_required
@require_POST
def plan_delete(request, plan_id):
    plan = get_object_or_404(RevisionPlan, pk=plan_id, owner=request.user)
    if request.POST.get("confirm") == "yes":
        plan.delete()
    return redirect("learning:plan_list")
