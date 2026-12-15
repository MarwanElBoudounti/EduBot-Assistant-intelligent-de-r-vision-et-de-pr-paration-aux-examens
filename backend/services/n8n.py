"""HTTP client for the existing n8n EduBot webhooks.

The browser never calls n8n. Secrets stay in this process.
POST requests are not retried: a retry could create a duplicate review.
"""

from __future__ import annotations

import json
import logging
import re
import uuid
from typing import Any

import httpx
from django.conf import settings
from django.core.cache import cache

logger = logging.getLogger("edubot.n8n")

VISIBLE_STATUSES = {"answered", "approved"}
TERMINAL_REVIEW_STATUSES = {"approved", "rejected"}
DROP_KEYS = {"draft_answer", "http_code"}

SIMULATED_ANSWER = (
    "Réponse pédagogique simulée pour le développement local. "
    "Ce texte ne provient pas de Gemini et n'a pas été validé par un enseignant."
)
SIMULATED_SOURCE = {
    "source": "Machine_Learning.pdf",
    "subject": "05_Machine_Learning",
    "document_id": "simulation",
    "simulated": True,
}


class N8NError(Exception):
    """Safe failure. `user_message` is the only text that may reach the UI."""

    def __init__(self, status: str, user_message: str, http_status: int | None = None):
        super().__init__(user_message)
        self.status = status
        self.user_message = user_message
        self.http_status = http_status


class N8NClient:
    def __init__(self, client: httpx.Client | None = None):
        self._client = client

    def check_connection(self) -> dict[str, Any]:
        """Probe infrastructure without generating text, sending mail, or indexing."""
        return {
            "n8n": _probe_http(f"{settings.N8N_BASE_URL}/healthz"),
            "qdrant": _probe_http(f"{settings.QDRANT_URL}/collections/edubot_courses"),
            "ollama": _probe_ollama(),
            "chat": {
                "state": "unchecked",
                "detail": "Non vérifié : un contrôle ne déclenche pas Gemini.",
            },
            "status": _probe_status(),
            "ingest": {
                "state": "unchecked",
                "detail": "Non vérifié : un contrôle ne déclenche pas d'indexation.",
            },
        }

    def chat(
        self,
        *,
        message: str,
        session_id: str,
        request_human_review: bool = False,
        mock_scenario: str | None = None,
    ) -> dict[str, Any]:
        if settings.EDUBOT_MOCK_MODE:
            return self._mock_chat(message, session_id, request_human_review, mock_scenario)
        payload = {
            "message": message,
            "session_id": str(session_id),
            "request_human_review": bool(request_human_review),
        }
        response = self._request(
            "POST",
            settings.N8N_CHAT_URL,
            settings.EDUBOT_CHAT_KEY,
            json=payload,
        )
        return _normalize(response, fallback_session=str(session_id))

    def status(self, *, request_id: str, session_id: str) -> dict[str, Any]:
        if settings.EDUBOT_MOCK_MODE:
            return self._mock_status(request_id, session_id)
        response = self._request(
            "GET",
            settings.N8N_STATUS_URL,
            settings.EDUBOT_CHAT_KEY,
            params={"request_id": request_id, "session_id": str(session_id)},
        )
        data = _normalize(response, fallback_session=str(session_id))
        data["request_id"] = str(data.get("request_id") or request_id)
        return data

    def ingest(self, *, file_path, source: str, subject: str, document_id: str) -> dict[str, Any]:
        if settings.EDUBOT_MOCK_MODE:
            return {
                "success": False,
                "status": "pending",
                "mock": True,
                "document_id": document_id,
                "message": (
                    "Mode simulation : le fichier est enregistré, "
                    "mais aucune indexation n8n n'a été envoyée."
                ),
            }
        if not settings.EDUBOT_INGEST_KEY:
            raise N8NError(
                "error",
                "La connexion au service d'indexation n'est pas configurée.",
                http_status=401,
            )
        headers = {settings.EDUBOT_HEADER_NAME: settings.EDUBOT_INGEST_KEY}
        with open(file_path, "rb") as handle:
            files = {"data": (source, handle, "application/pdf")}
            form = {"source": source, "subject": subject, "document_id": document_id}
            try:
                response = self._http().post(
                    settings.N8N_INGEST_URL,
                    data=form,
                    files=files,
                    headers=headers,
                    timeout=settings.N8N_TIMEOUT_SECONDS,
                )
            except httpx.TimeoutException as exc:
                raise N8NError(
                    "service_unavailable",
                    "L'indexation a dépassé le délai imparti.",
                ) from exc
            except httpx.HTTPError as exc:
                logger.warning("n8n ingest connection failure")
                raise N8NError(
                    "service_unavailable",
                    "Le service d'indexation est temporairement indisponible.",
                ) from exc
        return _read_json(response)

    def _request(self, method: str, url: str, key: str, **kwargs) -> httpx.Response:
        if not key:
            raise N8NError(
                "error",
                "La connexion au service EduBot n'est pas configurée.",
                http_status=401,
            )
        headers = {settings.EDUBOT_HEADER_NAME: key}
        if "json_body" in kwargs:
            kwargs["json"] = kwargs.pop("json_body")
        try:
            response = self._http().request(
                method,
                url,
                headers=headers,
                timeout=settings.N8N_TIMEOUT_SECONDS,
                **kwargs,
            )
        except httpx.TimeoutException as exc:
            logger.warning("n8n timeout method=%s", method)
            raise N8NError(
                "service_unavailable",
                "EduBot met trop de temps à répondre. Réessayez plus tard.",
            ) from exc
        except httpx.HTTPError as exc:
            logger.warning("n8n connection failure method=%s", method)
            raise N8NError(
                "service_unavailable",
                "EduBot est temporairement indisponible. Veuillez réessayer plus tard.",
            ) from exc
        logger.info("n8n response method=%s http=%s", method, response.status_code)
        return response

    def _http(self) -> httpx.Client:
        if self._client is not None:
            return self._client
        return httpx.Client(timeout=settings.N8N_TIMEOUT_SECONDS)

    def _mock_chat(self, message, session_id, request_human_review, scenario) -> dict[str, Any]:
        if not settings.EDUBOT_MOCK_MODE:
            raise N8NError(
                "error",
                "La simulation est désactivée. Aucune réponse locale n'a été produite.",
            )
        scenario = (scenario or "answered").strip().lower()
        if request_human_review and scenario == "answered":
            scenario = "pending_review"
        request_id = f"mock-{uuid.uuid4().hex[:12]}"
        base = {
            "success": True,
            "request_id": request_id,
            "session_id": str(session_id),
            "mock": True,
            "sources": [],
            "sources_count": 0,
            "rag_used": False,
            "quality_score": None,
            "quality_threshold": 80,
            "is_grounded": None,
            "requires_human_review": False,
        }
        if scenario in {"timeout", "invalid_json", "quota", "service_unavailable"}:
            return _mock_failure(scenario, request_id, session_id)
        if scenario == "pending_review":
            _store_mock(request_id, {**base, "status": "pending_review", "answer": None})
            return {
                **base,
                "status": "pending_review",
                "answer": None,
                "requires_human_review": True,
                "quality_score": 62,
                "message": "Votre réponse nécessite une validation par un enseignant.",
            }
        if scenario == "approved":
            approved = {
                **base,
                "status": "approved",
                "answer": _simulated_answer(message),
                "human_decision": "approved",
                "quality_score": 95,
                "is_grounded": True,
                "sources": [SIMULATED_SOURCE],
                "sources_count": 1,
                "rag_used": True,
                "reviewed_at": None,
            }
            _store_mock(request_id, approved)
            return {
                **base,
                "status": "pending_review",
                "answer": None,
                "requires_human_review": True,
                "quality_score": 95,
                "message": "Votre réponse nécessite une validation par un enseignant.",
            }
        if scenario == "rejected":
            _store_mock(
                request_id,
                {
                    **base,
                    "status": "rejected",
                    "answer": None,
                    "human_decision": "rejected",
                    "quality_score": 40,
                },
            )
            return {
                **base,
                "status": "pending_review",
                "answer": None,
                "requires_human_review": True,
                "quality_score": 40,
                "message": "Votre réponse nécessite une validation par un enseignant.",
            }
        return {
            **base,
            "status": "answered",
            "answer": _simulated_answer(message),
            "quality_score": 90,
            "is_grounded": True,
            "sources": [SIMULATED_SOURCE],
            "sources_count": 1,
            "rag_used": True,
            "requires_human_review": False,
        }

    def _mock_status(self, request_id: str, session_id: str) -> dict[str, Any]:
        if not settings.EDUBOT_MOCK_MODE:
            raise N8NError(
                "error",
                "La simulation est désactivée. Aucune décision locale n'a été produite.",
            )
        if not request_id or not session_id:
            raise N8NError("error", "Paramètres de suivi manquants.", http_status=400)
        stored = cache.get(_mock_key(request_id))
        if not stored or stored.get("session_id") != str(session_id):
            raise N8NError("error", "Demande introuvable.", http_status=404)
        payload = dict(stored)
        payload["mock"] = True
        if payload.get("status") not in VISIBLE_STATUSES:
            payload["answer"] = None
            payload["sources"] = []
            payload["sources_count"] = 0
        return _public_payload(payload)


def _simulated_answer(message: str) -> str:
    """Local placeholder content. It is never presented as a Gemini answer."""
    lowered = message.lower()
    count = _requested_count(message)
    if "examen blanc" in lowered and "json" in lowered:
        return json.dumps(
            {
                "title": "Examen blanc simulé",
                "questions": [_simulated_question(index, with_points=True) for index in range(1, count + 1)],
            },
            ensure_ascii=False,
        )
    if "qcm" in lowered and "json" in lowered:
        return json.dumps(
            {
                "title": "QCM simulé",
                "questions": [_simulated_question(index, with_points=False) for index in range(1, count + 1)],
            },
            ensure_ascii=False,
        )
    if "fiche de révision" in lowered:
        return (
            "# Fiche simulée\n\n"
            "Ce contenu est une simulation locale. Il ne provient pas de Gemini "
            "et n'a pas été validé par un enseignant.\n\n"
            "## Objectifs\n\n- Vérifier l'affichage d'une fiche.\n\n"
            "## Définitions\n\n- Simulation : réponse de développement.\n\n"
            "## Formules\n\n$$E = mc^2$$\n\n"
            "## Exemples\n\nExemple fictif destiné à l'interface.\n\n"
            "## Erreurs fréquentes\n\n- Prendre cette fiche pour un cours réel.\n\n"
            "## Synthèse\n\nActivez le mode réel pour interroger les documents indexés."
        )
    if "résous l'exercice" in lowered:
        return (
            "## Analyse de l'énoncé\n\nRésolution simulée, sans appel au modèle.\n\n"
            "## Données disponibles\n\nCelles présentes dans l'énoncé saisi.\n\n"
            "## Méthode de résolution\n\nÉtapes fictives pour vérifier l'interface.\n\n"
            "## Résultat final\n\nAucun résultat réel n'est calculé dans ce mode.\n\n"
            "## Vérification\n\nCette réponse n'est pas une correction d'enseignant."
        )
    return SIMULATED_ANSWER


def _requested_count(message: str) -> int:
    match = re.search(r"Nombre exact de questions\s*:\s*(\d+)", message)
    if not match:
        return 1
    return max(1, min(int(match.group(1)), 30))


def _simulated_question(index: int, with_points: bool) -> dict:
    item = {
        "prompt": f"Question simulée {index}. Ceci n'est pas une question issue de Gemini.",
        "choices": [
            "Proposition simulée A",
            "Proposition simulée B",
            "Proposition simulée C",
            "Proposition simulée D",
        ],
        "correct_index": 0,
        "explanation": "Correction simulée pour le développement local.",
    }
    if with_points:
        item["points"] = 1
    return item


def _mock_failure(scenario: str, request_id: str, session_id: str) -> dict[str, Any]:
    if scenario == "timeout":
        raise N8NError(
            "service_unavailable",
            "EduBot met trop de temps à répondre. Réessayez plus tard.",
        )
    if scenario == "invalid_json":
        raise N8NError(
            "error",
            "La réponse du service est illisible. Aucun contenu n'a été affiché.",
            http_status=502,
        )
    if scenario == "quota":
        raise N8NError(
            "error",
            "Le quota du service d'intelligence artificielle est atteint. Réessayez plus tard.",
            http_status=429,
        )
    raise N8NError(
        "service_unavailable",
        "EduBot est temporairement indisponible. Veuillez réessayer plus tard.",
        http_status=503,
    )


def _store_mock(request_id: str, payload: dict) -> None:
    cache.set(_mock_key(request_id), payload, timeout=60 * 60)


def _mock_key(request_id: str) -> str:
    return f"edubot-mock:{request_id}"


def _read_json(response: httpx.Response) -> dict[str, Any]:
    if response.status_code in {401, 403}:
        raise N8NError(
            "error",
            "Le service EduBot a refusé l'authentification.",
            http_status=response.status_code,
        )
    if response.status_code == 429 or (response.status_code >= 500 and _looks_like_quota(response)):
        raise N8NError(
            "error",
            "Le quota du service d'intelligence artificielle est atteint. Réessayez plus tard.",
            http_status=response.status_code or 429,
        )
    if response.status_code == 504:
        raise N8NError(
            "service_unavailable",
            "EduBot met trop de temps à répondre. Réessayez plus tard.",
            http_status=504,
        )
    if response.status_code == 404:
        raise N8NError("error", "Demande introuvable.", http_status=404)
    if response.status_code == 400:
        raise N8NError("error", "La requête envoyée au service est invalide.", http_status=400)
    if response.status_code >= 500:
        raise N8NError(
            "service_unavailable",
            "EduBot est temporairement indisponible. Veuillez réessayer plus tard.",
            http_status=response.status_code,
        )
    try:
        data = response.json()
    except ValueError as exc:
        raise N8NError(
            "error",
            "La réponse du service est illisible. Aucun contenu n'a été affiché.",
            http_status=response.status_code,
        ) from exc
    if not isinstance(data, dict):
        raise N8NError(
            "error",
            "La réponse du service est illisible. Aucun contenu n'a été affiché.",
            http_status=response.status_code,
        )
    return data


def _normalize(response: httpx.Response, *, fallback_session: str) -> dict[str, Any]:
    data = _read_json(response)
    status = str(data.get("status") or "")
    if response.status_code == 202 or status == "pending_review":
        status = "pending_review"
    if response.status_code == 503 or status == "service_unavailable":
        raise N8NError(
            "service_unavailable",
            "EduBot est temporairement indisponible. Veuillez réessayer plus tard.",
            http_status=response.status_code,
        )
    if data.get("success") is False and status in {"invalid_request", "not_found"}:
        message = "Demande introuvable." if status == "not_found" else "La requête de suivi est invalide."
        raise N8NError("error", message, http_status=response.status_code)
    data["status"] = status or "error"
    data["session_id"] = str(data.get("session_id") or fallback_session)
    return _public_payload(data)


def _public_payload(data: dict[str, Any]) -> dict[str, Any]:
    payload = {key: value for key, value in data.items() if key not in DROP_KEYS}
    status = payload.get("status")
    if status not in VISIBLE_STATUSES:
        payload["answer"] = None
        payload["sources"] = []
        payload["sources_count"] = 0
    else:
        payload["sources"] = _clean_sources(payload.get("sources"))
        payload["sources_count"] = len(payload["sources"])
        if not payload.get("answer"):
            payload["answer"] = None
    return payload


def _clean_sources(value: Any) -> list[dict[str, Any]]:
    if not isinstance(value, list):
        return []
    cleaned = []
    for item in value:
        if not isinstance(item, dict):
            continue
        source = item.get("source")
        if not isinstance(source, str) or not source.strip():
            continue
        cleaned.append(
            {
                "source": source.strip()[:255],
                "subject": _text(item.get("subject")),
                "document_id": _text(item.get("document_id")),
                "simulated": bool(item.get("simulated")),
            }
        )
    return cleaned


def _text(value: Any) -> str:
    if value is None:
        return ""
    return str(value)[:255]


def _looks_like_quota(response: httpx.Response) -> bool:
    if response.status_code == 429:
        return True
    try:
        raw = response.text or ""
    except Exception:
        return False
    sample = raw[:800].lower()
    return "resource_exhausted" in sample or "quota" in sample


def _probe_http(url: str) -> dict[str, str]:
    try:
        response = httpx.get(url, timeout=5)
    except httpx.TimeoutException:
        return {"state": "unavailable", "detail": "Délai dépassé."}
    except httpx.HTTPError:
        return {"state": "unavailable", "detail": "Connexion impossible."}
    if response.status_code == 200:
        return {"state": "available", "detail": "Réponse HTTP 200."}
    if response.status_code in {401, 403}:
        return {"state": "auth_error", "detail": "Authentification refusée."}
    return {"state": "unavailable", "detail": f"HTTP {response.status_code}."}


def _probe_ollama() -> dict[str, str]:
    url = f"{settings.OLLAMA_URL}/api/tags"
    try:
        response = httpx.get(url, timeout=5)
    except httpx.TimeoutException:
        return {"state": "unavailable", "detail": "Délai dépassé."}
    except httpx.HTTPError:
        return {"state": "unavailable", "detail": "Connexion impossible."}
    if response.status_code != 200:
        return {"state": "unavailable", "detail": f"HTTP {response.status_code}."}
    try:
        payload = response.json()
    except ValueError:
        return {"state": "unavailable", "detail": "Réponse illisible."}
    names = []
    for item in payload.get("models") or []:
        if isinstance(item, dict) and isinstance(item.get("name"), str):
            names.append(item["name"])
    expected = settings.OLLAMA_EMBED_MODEL
    if any(name == expected or name.startswith(expected + ":") for name in names):
        return {"state": "available", "detail": "Le modèle d'embeddings répond."}
    return {"state": "unavailable", "detail": "Ollama répond, le modèle d'embeddings est absent."}


def _probe_status() -> dict[str, str]:
    if not settings.EDUBOT_CHAT_KEY:
        return {"state": "auth_error", "detail": "Clé absente côté serveur."}
    try:
        response = httpx.get(
            settings.N8N_STATUS_URL,
            headers={settings.EDUBOT_HEADER_NAME: settings.EDUBOT_CHAT_KEY},
            timeout=5,
        )
    except httpx.TimeoutException:
        return {"state": "unavailable", "detail": "Délai dépassé."}
    except httpx.HTTPError:
        return {"state": "unavailable", "detail": "Connexion impossible."}
    if response.status_code == 400:
        return {
            "state": "available",
            "detail": "Authentification acceptée. Les paramètres de contrôle étaient absents.",
        }
    if response.status_code in {401, 403}:
        return {"state": "auth_error", "detail": "La clé a été refusée."}
    if response.status_code == 429 or (response.status_code >= 500 and _looks_like_quota(response)):
        return {"state": "quota", "detail": "Quota atteint."}
    return {"state": "unavailable", "detail": f"HTTP {response.status_code}."}


def send_chat_message(*, message: str, session_id: str, request_human_review: bool = False, mock_scenario: str | None = None):
    return N8NClient().chat(
        message=message,
        session_id=session_id,
        request_human_review=request_human_review,
        mock_scenario=mock_scenario,
    )


def get_request_status(*, request_id: str, session_id: str):
    return N8NClient().status(request_id=request_id, session_id=session_id)


def ingest_document(*, file_path, source: str, subject: str, document_id: str):
    return N8NClient().ingest(
        file_path=file_path,
        source=source,
        subject=subject,
        document_id=document_id,
    )


def check_connection():
    return N8NClient().check_connection()
