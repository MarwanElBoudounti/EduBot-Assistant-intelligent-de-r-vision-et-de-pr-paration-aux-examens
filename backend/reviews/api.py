from django.http import Http404
from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from chatbot.models import AIRequest
from chatbot.services import present
from learning.services import materialize_request
from reviews.services import can_view_request, refresh_request


class StatusView(APIView):
    permission_classes = [IsAuthenticated]

    def get(self, request, ai_request_id):
        ai_request = AIRequest.objects.filter(pk=ai_request_id).first()
        if ai_request is None or not can_view_request(request.user, ai_request):
            raise Http404
        supplied_session = request.query_params.get("session_id")
        supplied_request = request.query_params.get("request_id")
        if supplied_session or supplied_request:
            if supplied_session != str(ai_request.session_id) or supplied_request != ai_request.request_id:
                raise Http404
        refresh_request(ai_request)
        ai_request.refresh_from_db()
        materialize_request(ai_request)
        ai_request.refresh_from_db()
        return Response(present(ai_request, request.user))
