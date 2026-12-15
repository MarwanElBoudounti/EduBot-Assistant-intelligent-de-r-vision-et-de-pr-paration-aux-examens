import logging

from rest_framework.permissions import IsAuthenticated
from rest_framework.response import Response
from rest_framework.views import APIView

from chatbot.models import Conversation
from chatbot.services import ConversationBusy, present, send_message

logger = logging.getLogger("edubot.chat")


class MessageCreateView(APIView):
    permission_classes = [IsAuthenticated]

    def post(self, request, conversation_id):
        conversation = Conversation.objects.filter(pk=conversation_id, owner=request.user).first()
        if conversation is None:
            return Response({"detail": "Conversation introuvable."}, status=404)
        text = request.data.get("message", "")
        review = request.data.get("request_human_review") in {True, "true", "on", "1", 1}
        scenario = request.data.get("mock_scenario") or "answered"
        try:
            ai = send_message(
                user=request.user,
                conversation=conversation,
                text=text,
                request_human_review=review,
                mock_scenario=str(scenario),
            )
        except ConversationBusy:
            return Response({"detail": "Une réponse est déjà en cours pour cette conversation."}, status=409)
        except ValueError as exc:
            return Response({"detail": str(exc)}, status=400)
        except Exception:
            logger.exception("chat send failed")
            return Response(
                {"detail": "La demande n'a pas pu être envoyée. Réessayez."},
                status=500,
            )
        return Response(present(ai, request.user))
