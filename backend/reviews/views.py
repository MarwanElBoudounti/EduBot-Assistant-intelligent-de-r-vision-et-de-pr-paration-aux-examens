from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.views.decorators.http import require_POST

from learning.display import activity_link, is_secret_payload, is_technical_prompt
from learning.services import materialize_request
from reviews.services import can_view_request, refresh_request, requests_for


@login_required
def review_list(request):
    if request.user.profile.role == "student":
        queryset = request.user.ai_requests.all()
    else:
        own = request.user.ai_requests.all()
        taught = requests_for(request.user)
        queryset = (own | taught).distinct()
    status = request.GET.get("status", "")
    if status:
        queryset = queryset.filter(status=status)
    items = list(queryset.select_related("user", "subject", "human_review", "user_message")[:100])
    for item in items:
        materialize_request(item)
    return render(request, "reviews/list.html", {"requests": items, "status": status})


@login_required
def review_detail(request, ai_request_id):
    from chatbot.models import AIRequest

    ai_request = get_object_or_404(
        AIRequest.objects.select_related("user", "subject", "assistant_message", "user_message"),
        pk=ai_request_id,
    )
    if not can_view_request(request.user, ai_request):
        from django.http import Http404

        raise Http404
    materialize_request(ai_request)
    ai_request.refresh_from_db()
    content = ai_request.assistant_message.content if ai_request.assistant_message_id else ""
    show_answer = (
        ai_request.answer_visible
        and bool(content)
        and not is_secret_payload(content)
        and not is_technical_prompt(content)
    )
    return render(
        request,
        "reviews/detail.html",
        {"ai_request": ai_request, "show_answer": show_answer},
    )


@login_required
@require_POST
def review_refresh(request, ai_request_id):
    from chatbot.models import AIRequest
    from django.http import Http404

    ai_request = get_object_or_404(AIRequest, pk=ai_request_id)
    if not can_view_request(request.user, ai_request):
        raise Http404
    refresh_request(ai_request)
    ai_request.refresh_from_db()
    materialize_request(ai_request)
    link = activity_link(ai_request)
    if link:
        return redirect(link["url"])
    return redirect("reviews:detail", ai_request_id=ai_request.id)
