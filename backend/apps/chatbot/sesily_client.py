"""
apps/chatbot/sesily_client.py
-----------------------------
Client HTTP minimal pour l'API Sesily AI (service agronome externe).

Sesily garde l'historique de chaque session en mémoire : on n'envoie jamais
l'historique, seulement le dernier message. Les sessions disparaissent à chaque
redémarrage de Sesily (réponse 404) : c'est à l'appelant d'en recréer une.

Toutes les erreurs sont levées sous forme de SesilyError, avec un `code` stable
que la vue traduit en réponse HTTP :
    invalid          400 — entrée refusée par Sesily (message affichable)
    session_lost     404 — session inconnue (Sesily a redémarré)
    busy             409 — le message précédent est encore en cours
    timeout          —   — pas de réponse dans le délai (NE PAS relancer)
    llm_unavailable  —   — Sesily a répondu 200 mais sans atteindre son LLM
    upstream         —   — toute autre panne (502, proxy, réponse non JSON…)
"""
import logging

import requests
from django.conf import settings

logger = logging.getLogger(__name__)

# Sesily renvoie 200 avec ce texte quand son LLM est injoignable.
LLM_FAILURE_PREFIX = "Sorry, I couldn't reach the language model"

MAX_MESSAGE_LENGTH = 8000


class SesilyError(Exception):
    def __init__(self, code: str, message: str = '', status: int = None):
        super().__init__(message or code)
        self.code = code
        self.message = message
        self.status = status


def is_configured() -> bool:
    return bool(getattr(settings, 'SESILY_API_URL', ''))


class SesilyClient:
    def __init__(self, base_url: str = None, timeout: int = None):
        self.base_url = (base_url or settings.SESILY_API_URL).rstrip('/')
        # Les réponses peuvent dépasser 70 s : au moins 180 s pour /api/chat.
        self.chat_timeout = timeout or settings.SESILY_TIMEOUT
        self.short_timeout = 30

    # ── API publique ──────────────────────────────────────────────────────
    def create_session(self, location: dict = None) -> dict:
        """POST /api/session → {'session_id', 'location'}"""
        body = {}
        if location:
            body = {'lat': location['lat'], 'lon': location['lon']}
        return self._request('POST', '/api/session', body, self.short_timeout)

    def chat(self, session_id: str, message: str) -> dict:
        """POST /api/chat → {'reply', 'location', 'profile', 'data_used'}"""
        data = self._request(
            'POST', '/api/chat',
            {'session_id': session_id, 'message': message},
            self.chat_timeout,
        )
        reply = data.get('reply')
        if not isinstance(reply, str) or not reply.strip():
            raise SesilyError('upstream', 'Réponse Sesily sans texte.')
        if reply.startswith(LLM_FAILURE_PREFIX):
            raise SesilyError('llm_unavailable', reply)
        return data

    def set_location(self, session_id: str, location: dict) -> dict:
        """PUT /api/session/<id>/location — appliqué au prochain message."""
        return self._request(
            'PUT', f'/api/session/{session_id}/location',
            {'lat': location['lat'], 'lon': location['lon']},
            self.short_timeout,
        )

    # ── Interne ───────────────────────────────────────────────────────────
    def _request(self, method: str, path: str, body: dict, timeout: int) -> dict:
        url = f'{self.base_url}{path}'
        try:
            resp = requests.request(method, url, json=body, timeout=timeout)
        except requests.Timeout:
            logger.warning('Sesily timeout after %ss on %s %s', timeout, method, path)
            raise SesilyError('timeout', 'Sesily met trop de temps à répondre.')
        except requests.RequestException as e:
            logger.error('Sesily unreachable (%s %s): %s', method, path, e)
            raise SesilyError('upstream', 'Sesily est injoignable.')

        # Les erreurs de proxy / timeouts amont ne sont pas toujours du JSON.
        try:
            data = resp.json()
        except ValueError:
            data = None
        error_msg = data.get('error') if isinstance(data, dict) else None

        if resp.status_code == 400:
            raise SesilyError('invalid', error_msg or 'Requête invalide.', 400)
        if resp.status_code == 404:
            raise SesilyError('session_lost', error_msg or 'Session inconnue.', 404)
        if resp.status_code == 409:
            raise SesilyError('busy', error_msg or 'Réponse précédente en cours.', 409)
        if resp.status_code >= 400 or not isinstance(data, dict):
            logger.error('Sesily %s %s → HTTP %s: %s', method, path,
                         resp.status_code, (resp.text or '')[:300])
            raise SesilyError('upstream', error_msg or 'Sesily n\'a pas pu répondre.',
                              resp.status_code)
        return data
