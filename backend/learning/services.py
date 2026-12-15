"""Learning activities reuse the chat API and accept only validated JSON."""

from django.utils import timezone

from chatbot.models import Conversation
from chatbot.services import ConversationBusy, send_message
from learning.display import (
    exam_label,
    exercise_label,
    is_secret_payload,
    is_technical_prompt,
    plan_label,
    quiz_label,
    sheet_label,
)
from learning.models import ExamQuestion, GenerationStatus, QuizQuestion
from learning.schema import parse_exam, parse_quiz

VISIBLE = {"answered", "approved"}
INVALID_MESSAGE = (
    "La réponse ne respecte pas le schéma attendu. "
    "Aucune question n'a été enregistrée."
)


def generate_quiz(*, user, subject, difficulty, question_count, request_human_review, mock_scenario):
    prompt = (
        "Produis un QCM de révision. "
        "Réponds uniquement avec un objet JSON valide, sans texte autour, "
        "selon ce schéma : "
        '{"title":"titre","questions":[{"prompt":"énoncé","choices":["a","b","c","d"],'
        '"correct_index":0,"explanation":"justification"}]}. '
        f"Nombre exact de questions : {question_count}. "
        "Chaque question a exactement quatre propositions. "
        f"Matière : {subject.name}. Difficulté : {difficulty}."
    )
    conversation = Conversation.objects.create(
        owner=user,
        subject=subject,
        title=f"QCM · {subject.name}"[:140],
    )
    ai = _ask(user, conversation, prompt, request_human_review, mock_scenario)
    from learning.models import Quiz

    quiz = Quiz.objects.create(
        owner=user,
        subject=subject,
        ai_request=ai,
        difficulty=difficulty,
        question_count=question_count,
        is_mock=ai.is_mock,
    )
    apply_quiz(quiz)
    _point_notification(user, conversation.id, f"/learning/quizzes/{quiz.id}/")
    return quiz


def generate_exam(*, user, subjects, difficulty, duration_minutes, question_count, request_human_review, mock_scenario):
    names = ", ".join(subject.name for subject in subjects)
    prompt = (
        "Produis un examen blanc. "
        "Réponds uniquement avec un objet JSON valide, sans texte autour, "
        "selon ce schéma : "
        '{"title":"titre","questions":[{"prompt":"énoncé","choices":["a","b","c","d"],'
        '"correct_index":0,"points":1,"explanation":"justification"}]}. '
        f"Nombre exact de questions : {question_count}. "
        "Chaque question a exactement quatre propositions et un barème entier points. "
        f"Matières : {names}. Difficulté : {difficulty}. "
        f"Durée conseillée : {duration_minutes} minutes."
    )
    conversation = Conversation.objects.create(
        owner=user,
        subject=subjects[0],
        title=f"Examen · {subjects[0].name}"[:140],
    )
    ai = _ask(user, conversation, prompt, request_human_review, mock_scenario)
    from learning.models import MockExam

    exam = MockExam.objects.create(
        owner=user,
        ai_request=ai,
        difficulty=difficulty,
        duration_minutes=duration_minutes,
        question_count=question_count,
        is_mock=ai.is_mock,
    )
    exam.subjects.set(subjects)
    apply_exam(exam)
    _point_notification(user, conversation.id, f"/learning/exams/{exam.id}/")
    return exam


def generate_sheet(*, user, subject, request_human_review, mock_scenario):
    prompt = (
        f"Rédige une fiche de révision Markdown pour la matière {subject.name}. "
        "Inclus, dans cet ordre : titre, objectifs, notions essentielles, définitions, "
        "formules, exemples, erreurs fréquentes et synthèse. "
        "N'invente pas de source. Termine par une section Sources consultées "
        "uniquement si des documents ont réellement été utilisés."
    )
    conversation = Conversation.objects.create(
        owner=user,
        subject=subject,
        title=f"Fiche · {subject.name}"[:140],
    )
    ai = _ask(user, conversation, prompt, request_human_review, mock_scenario)
    from learning.models import RevisionSheet

    sheet = RevisionSheet.objects.create(
        owner=user,
        subject=subject,
        ai_request=ai,
        title=f"Fiche · {subject.name}"[:180],
        is_mock=ai.is_mock,
    )
    apply_sheet(sheet)
    return sheet


def generate_exercise(*, user, subject, statement, level, request_human_review, mock_scenario):
    prompt = (
        "Résous l'exercice suivant de façon pédagogique. "
        "Structure la réponse en Markdown : analyse de l'énoncé, données, méthode, "
        "formules, résolution étape par étape, résultat final et vérification.\n\n"
        f"Niveau : {level}.\n"
        f"Matière : {subject.name if subject else 'non précisée'}.\n"
        f"Énoncé :\n{statement}"
    )
    conversation = Conversation.objects.create(
        owner=user,
        subject=subject,
        title="Exercice" if subject is None else f"Exercice · {subject.name}"[:140],
    )
    ai = _ask(user, conversation, prompt, request_human_review, mock_scenario)
    from learning.models import Exercise

    exercise = Exercise.objects.create(
        owner=user,
        subject=subject,
        ai_request=ai,
        level=level,
        statement=statement.strip(),
        is_mock=ai.is_mock,
    )
    apply_exercise(exercise)
    return exercise


def materialize_request(ai_request) -> None:
    for quiz in ai_request.quizzes.all():
        apply_quiz(quiz)
    for exam in ai_request.mock_exams.all():
        apply_exam(exam)
    for sheet in ai_request.revision_sheets.all():
        apply_sheet(sheet)
    for exercise in ai_request.exercises.all():
        apply_exercise(exercise)
    for plan in ai_request.revision_plans.all():
        apply_plan(plan)


def apply_quiz(quiz) -> None:
    ai = quiz.ai_request
    _scrub_hidden_draft(ai)
    already_ready = quiz.status == GenerationStatus.READY and quiz.questions.exists()
    answer = _candidate_answer(ai, quiz.visible_markdown, already_ready)
    quiz.is_mock = bool(ai and ai.is_mock)
    label = quiz_label(quiz)
    if answer and is_secret_payload(answer):
        parsed = parse_quiz(answer, quiz.question_count)
        if parsed is None:
            quiz.questions.all().delete()
            quiz.visible_markdown = ""
            quiz.status = GenerationStatus.INVALID
            quiz.safe_message = INVALID_MESSAGE
        else:
            _replace_quiz_questions(quiz, parsed["questions"])
            quiz.title = label[:180]
            quiz.visible_markdown = ""
            quiz.status = GenerationStatus.READY
            quiz.safe_message = ""
        _clear_assistant_answer(ai)
    elif answer and not is_secret_payload(answer):
        quiz.questions.all().delete()
        quiz.visible_markdown = ""
        quiz.status = GenerationStatus.INVALID
        quiz.safe_message = INVALID_MESSAGE
        _clear_assistant_answer(ai)
    elif quiz.status == GenerationStatus.READY and quiz.questions.exists():
        quiz.visible_markdown = ""
        quiz.title = label[:180]
    else:
        quiz.questions.all().delete()
        quiz.visible_markdown = ""
        quiz.status = _status_from_ai(ai)
        quiz.safe_message = _status_message("QCM", quiz.status)
        quiz.title = label[:180]
    _relabel_request(ai, label)
    quiz.save()


def apply_exam(exam) -> None:
    ai = exam.ai_request
    _scrub_hidden_draft(ai)
    already_ready = exam.status == GenerationStatus.READY and exam.questions.exists()
    answer = _candidate_answer(ai, exam.visible_markdown, already_ready)
    exam.is_mock = bool(ai and ai.is_mock)
    label = exam_label(exam)
    if answer and is_secret_payload(answer):
        parsed = parse_exam(answer, exam.question_count)
        if parsed is None:
            exam.questions.all().delete()
            exam.visible_markdown = ""
            exam.status = GenerationStatus.INVALID
            exam.safe_message = INVALID_MESSAGE
        else:
            _replace_exam_questions(exam, parsed["questions"])
            exam.title = label[:180]
            exam.visible_markdown = ""
            exam.status = GenerationStatus.READY
            exam.safe_message = ""
        _clear_assistant_answer(ai)
    elif answer and not is_secret_payload(answer):
        exam.questions.all().delete()
        exam.visible_markdown = ""
        exam.status = GenerationStatus.INVALID
        exam.safe_message = INVALID_MESSAGE
        _clear_assistant_answer(ai)
    elif exam.status == GenerationStatus.READY and exam.questions.exists():
        exam.visible_markdown = ""
        exam.title = label[:180]
    else:
        exam.questions.all().delete()
        exam.visible_markdown = ""
        exam.status = _status_from_ai(ai)
        exam.safe_message = _status_message("Examen", exam.status)
        exam.title = label[:180]
    _relabel_request(ai, label)
    exam.save()


def apply_sheet(sheet) -> None:
    ai = sheet.ai_request
    answer = _visible_answer(ai)
    sheet.is_mock = bool(ai and ai.is_mock)
    label = sheet_label(sheet)
    if answer and is_secret_payload(answer):
        sheet.content = ""
        sheet.status = GenerationStatus.INVALID
        sheet.safe_message = INVALID_MESSAGE
        _clear_assistant_answer(ai)
    elif answer:
        sheet.content = answer
        sheet.title = label[:180]
        sheet.status = GenerationStatus.READY
        sheet.safe_message = ""
    elif sheet.status == GenerationStatus.READY and sheet.content and not is_secret_payload(sheet.content):
        sheet.title = label[:180]
    else:
        sheet.content = ""
        sheet.title = label[:180]
        sheet.status = _status_from_ai(ai)
        sheet.safe_message = _status_message("Fiche", sheet.status)
    _relabel_request(ai, label)
    sheet.save()


def suggest_plan(plan, *, request_human_review: bool, mock_scenario: str | None):
    subject_name = plan.subject.name if plan.subject_id else "non précisée"
    prompt = (
        "Propose un planning de révision en Markdown, à partir uniquement des contraintes suivantes. "
        "N'invente pas de source documentaire. Structure : objectif, créneaux, priorité, "
        "et ce qu'il faut revoir en premier.\n\n"
        f"Titre : {plan.title}\n"
        f"Matière : {subject_name}\n"
        f"Date d'examen : {plan.exam_date or 'non précisée'}\n"
        f"Priorité : {plan.get_priority_display()}\n"
        f"Disponibilités : {plan.availability or 'non précisées'}\n"
        f"Notes : {plan.notes or 'aucune'}"
    )
    conversation = Conversation.objects.create(
        owner=plan.owner,
        subject=plan.subject,
        title=f"Planning · {plan.title}"[:140],
    )
    ai = _ask(plan.owner, conversation, prompt, request_human_review, mock_scenario)
    plan.ai_request = ai
    plan.is_mock = ai.is_mock
    apply_plan(plan)
    return plan


def apply_plan(plan) -> None:
    ai = plan.ai_request
    answer = _visible_answer(ai)
    plan.is_mock = bool(ai and ai.is_mock)
    label = plan_label(plan)
    if answer and is_secret_payload(answer):
        plan.suggestion = ""
        plan.status = GenerationStatus.INVALID
        plan.safe_message = INVALID_MESSAGE
        _clear_assistant_answer(ai)
    elif answer:
        plan.suggestion = answer
        plan.status = GenerationStatus.READY
        plan.safe_message = ""
    elif plan.status == GenerationStatus.READY and plan.suggestion and not is_secret_payload(plan.suggestion):
        plan.safe_message = ""
    else:
        plan.suggestion = ""
        plan.status = _status_from_ai(ai) if ai else "saved"
        plan.safe_message = _status_message("Planning", plan.status) if ai else ""
    _relabel_request(ai, label)
    plan.save()


def apply_exercise(exercise) -> None:
    ai = exercise.ai_request
    answer = _visible_answer(ai)
    exercise.is_mock = bool(ai and ai.is_mock)
    label = exercise_label(exercise)
    if answer and is_secret_payload(answer):
        exercise.solution = ""
        exercise.status = GenerationStatus.INVALID
        exercise.safe_message = INVALID_MESSAGE
        _clear_assistant_answer(ai)
    elif answer:
        exercise.solution = answer
        exercise.status = GenerationStatus.READY
        exercise.safe_message = ""
    elif exercise.status == GenerationStatus.READY and exercise.solution and not is_secret_payload(exercise.solution):
        exercise.safe_message = ""
    else:
        exercise.solution = ""
        exercise.status = _status_from_ai(ai)
        exercise.safe_message = _status_message("Exercice", exercise.status)
    _relabel_request(ai, label, public_text=exercise.statement.strip())
    exercise.save()


def grade_questions(questions, submitted: dict) -> tuple[float, float, dict]:
    score = 0
    max_score = 0
    stored = {}
    for question in questions:
        max_score += question.points
        raw = submitted.get(str(question.position), submitted.get(question.position))
        try:
            chosen = int(raw)
        except (TypeError, ValueError):
            stored[str(question.position)] = None
            continue
        if chosen not in {0, 1, 2, 3}:
            stored[str(question.position)] = None
            continue
        stored[str(question.position)] = chosen
        if chosen == question.correct_index:
            score += question.points
    return float(score), float(max_score), stored


def exam_is_expired(exam) -> bool:
    if not exam.started_at:
        return False
    deadline = exam.started_at + timezone.timedelta(minutes=exam.duration_minutes)
    return timezone.now() > deadline


def _ask(user, conversation, prompt, request_human_review, mock_scenario):
    try:
        return send_message(
            user=user,
            conversation=conversation,
            text=prompt,
            request_human_review=request_human_review,
            mock_scenario=mock_scenario,
        )
    except ConversationBusy as exc:
        raise ValueError("Une génération est déjà en cours pour cette demande.") from exc


def _candidate_answer(ai, stored_fallback: str, already_ready: bool) -> str:
    answer = _visible_answer(ai)
    if answer:
        return answer
    if already_ready or ai is None or ai.status not in VISIBLE:
        return ""
    if is_secret_payload(stored_fallback):
        return stored_fallback.strip()
    return ""


def _scrub_hidden_draft(ai) -> None:
    if ai is None or ai.status in VISIBLE or ai.assistant_message_id is None:
        return
    message = ai.assistant_message
    if message.content:
        message.content = ""
        message.save(update_fields=["content"])


def _point_notification(user, conversation_id, url: str) -> None:
    from core.models import Notification

    Notification.objects.filter(user=user, url=f"/chat/{conversation_id}/").update(url=url)


def _visible_answer(ai) -> str:
    if ai is None or ai.status not in VISIBLE or ai.assistant_message_id is None:
        return ""
    content = ai.assistant_message.content or ""
    return content.strip()


def sanitize_conversation(conversation) -> None:
    """Turn stored technical prompts and structured JSON into the public learning view."""
    for ai_request in conversation.ai_requests.all():
        materialize_request(ai_request)


def _replace_quiz_questions(quiz, questions) -> None:
    existing = list(quiz.questions.order_by("position"))
    if len(existing) == len(questions) and all(_same_question(old, new) for old, new in zip(existing, questions)):
        return
    quiz.questions.all().delete()
    for position, item in enumerate(questions, start=1):
        QuizQuestion.objects.create(quiz=quiz, position=position, **item)


def _replace_exam_questions(exam, questions) -> None:
    existing = list(exam.questions.order_by("position"))
    if len(existing) == len(questions) and all(_same_question(old, new) for old, new in zip(existing, questions)):
        return
    exam.questions.all().delete()
    for position, item in enumerate(questions, start=1):
        ExamQuestion.objects.create(exam=exam, position=position, **item)


def _same_question(stored, incoming) -> bool:
    return (
        stored.prompt == incoming["prompt"]
        and list(stored.choices) == incoming["choices"]
        and stored.correct_index == incoming["correct_index"]
        and stored.explanation == incoming["explanation"]
        and stored.points == incoming["points"]
    )


def _clear_assistant_answer(ai) -> None:
    message = ai.assistant_message if ai and ai.assistant_message_id else None
    if message is None or not message.content:
        return
    message.content = ""
    message.save(update_fields=["content"])


def _relabel_request(ai, label: str, public_text: str | None = None) -> None:
    if ai is None or ai.user_message_id is None:
        return
    message = ai.user_message
    if is_technical_prompt(message.content):
        message.content = (public_text or label)[:4000]
        message.save(update_fields=["content"])
    conversation = ai.conversation
    technical_title = conversation.title.startswith(
        ("QCM ·", "Examen ·", "Fiche ·", "Exercice", "Planning ·")
    ) or conversation.title in {"", "Nouvelle conversation"}
    if technical_title:
        conversation.title = label[:140]
        conversation.save(update_fields=["title", "updated_at"])


def _status_message(kind: str, status: str) -> str:
    if status == GenerationStatus.PENDING_REVIEW:
        return f"{kind} : en attente de validation. Le contenu reste masqué."
    if status == GenerationStatus.REJECTED:
        return f"{kind} : validation refusée. Vous pouvez faire une nouvelle demande."
    if status == GenerationStatus.INVALID:
        return INVALID_MESSAGE
    if status == GenerationStatus.UNAVAILABLE:
        return "Le service est temporairement indisponible. Vous pouvez réessayer plus tard."
    return ""


def _status_from_ai(ai) -> str:
    if ai is None:
        return GenerationStatus.ERROR
    mapping = {
        "pending_review": GenerationStatus.PENDING_REVIEW,
        "rejected": GenerationStatus.REJECTED,
        "service_unavailable": GenerationStatus.UNAVAILABLE,
        "answered": GenerationStatus.INVALID,
        "approved": GenerationStatus.INVALID,
    }
    return mapping.get(ai.status, GenerationStatus.ERROR)
