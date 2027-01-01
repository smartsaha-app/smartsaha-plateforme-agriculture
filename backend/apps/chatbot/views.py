"""
apps/chatbot/views.py
---------------------
v2.0 — Vues enrichies avec :
  - SmartAssistantViewSet : orchestrateur intelligent (mémoire + RAG + router)
  - Sessions de chat persistantes
  - Feedback utilisateur (👍/👎)
  - Conservation de tous les endpoints legacy existants

ViewSets disponibles :
    SmartAssistantViewSet     — ★ NOUVEAU : endpoint intelligent  → /api/v2/smart-assistant/
    AgriAssistantViewSet      — OpenRouter multi-modèles          → /api/v2/assistant/
    GeminiAssistantViewSet    — Google Gemini                     → /api/v2/gemini-assistant/
    MistralAssistantViewSet   — Mistral AI (public)               → /api/v2/mistral-assistant/

APIViews :
    AgronomyAssistantAPIView  — Mistral RAG + contexte parcel     → /api/v2/agronomy/
    ChatSessionListView       — Liste des sessions de chat         → /api/v2/chat/sessions/
    ChatSessionDetailView     — Détail d'une session               → /api/v2/chat/sessions/<uuid>/
    ChatFeedbackView          — Feedback sur un message            → /api/v2/chat/feedback/
    assistant_agronome_page   — page HTML                          → /assistant-agronome/
    assistant_agronome_api    — endpoint JSON CSRF-exempt           → /api/assistant-agronome/
"""
import json
import logging

from django.contrib.auth.decorators import login_required
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction

logger = logging.getLogger(__name__)
from django.http import JsonResponse
from django.shortcuts import render
from django.utils import timezone
from django.views.decorators.csrf import csrf_exempt

from rest_framework import viewsets, status
from rest_framework.decorators import action
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from drf_spectacular.utils import extend_schema, OpenApiParameter, OpenApiTypes

from apps.chatbot.services import (
    SimpleAIClient,
    RobustGeminiClient,
    MistralAgentClient,
    MistralRAGClient,
    SmartAssistant,
)
from apps.chatbot.models import ChatSession, ChatMessage, ChatFeedback, KnowledgeEntry
from apps.chatbot import sesily_client
from apps.chatbot.sesily_client import SesilyClient, SesilyError

# ──────────────────────────────────────────────────────────────────────────────
# Instances partagées — instanciées à la demande (lazy)
# ──────────────────────────────────────────────────────────────────────────────
_mistral_rag_client = None
_smart_assistant = None


def _get_mistral_rag():
    global _mistral_rag_client
    if _mistral_rag_client is None:
        _mistral_rag_client = MistralRAGClient()
    return _mistral_rag_client


def _get_smart_assistant():
    global _smart_assistant
    if _smart_assistant is None:
        _smart_assistant = SmartAssistant()
    return _smart_assistant


# ══════════════════════════════════════════════════════════════════════════════
# ★ SmartAssistantViewSet — Endpoint intelligent principal (NOUVEAU)
# ══════════════════════════════════════════════════════════════════════════════
class SmartAssistantViewSet(viewsets.ViewSet):
    """
    Endpoint intelligent avec :
    - Mémoire conversationnelle (sessions persistantes)
    - Détection automatique de langue (FR/EN/MG)
    - Routage intelligent multi-modèles
    - Contexte RAG enrichi (parcelle + KB FOFIFA/FAOSTAT + alertes)
    - Feedback utilisateur
    """
    throttle_scope = 'sesily'

    def get_permissions(self):
        """Gestion dynamique des permissions."""
        if self.action == 'ask_public':
            return [AllowAny()]
        return [IsAuthenticated()]

    def get_throttles(self):
        """Chaque message Sesily coûte des crédits LLM : limite par utilisateur."""
        if self.action == 'create' and sesily_client.is_configured():
            return [ScopedRateThrottle()]
        return []

    @extend_schema(
        summary="Poser une question intelligente (Smart Assistant)",
        tags=['Assistant IA v2'],
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT}
    )
    def create(self, request):
        """POST /api/v2/smart-assistant/ — Question avec IA intelligente"""
        question = request.data.get('question', '').strip()
        if not question:
            return Response(
                {'error': 'Le champ "question" est requis'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if sesily_client.is_configured():
            return self._create_with_sesily(request, question)

        session_id = request.data.get('session_id')
        parcel_id = request.data.get('parcel_id')
        crop_name = request.data.get('crop_name')
        user_modules = request.data.get('user_modules', {})

        # Plan GRATUIT (Basique) : recherche web désactivée, historique limité à 3
        # Plan PRO (Avancé)     : recherche web selon le choix, historique complet (8)
        is_pro = request.user.is_authenticated and request.user.is_pro_active()
        search_enabled = request.data.get('search_enabled', False) if is_pro else False
        history_limit = 8 if is_pro else 3

        try:
            # 1. Récupérer ou créer la session de chat
            session = self._get_or_create_session(request.user, session_id, parcel_id)

            # 2. Sauvegarder le message utilisateur
            user_msg = ChatMessage.objects.create(
                session=session,
                role='user',
                content=question,
            )

            # 3. Récupérer l'historique de conversation
            chat_history = session.get_history(last_n=history_limit)

            # 4. Appeler le SmartAssistant
            assistant = _get_smart_assistant()
            result = assistant.ask(
                question=question,
                parcel_uuid=parcel_id,
                user_modules=user_modules,
                chat_history=chat_history,
                crop_name=crop_name,
                user=request.user if request.user.is_authenticated else None,
                search_enabled=search_enabled,
            )

            # 5. Sauvegarder la réponse
            assistant_msg = ChatMessage.objects.create(
                session=session,
                role='assistant',
                content=result['answer'],
                metadata={
                    'provider': result['provider'],
                    'model': result['model'],
                    'intent': result['intent'],
                    'language': result['language'],
                    'response_time_ms': result['response_time_ms'],
                    'confidence': result['confidence'],
                    'context_used': result['context_used'],
                },
            )

            # 6. Auto-générer le titre de session si premier message
            session.auto_title()

            # 7. Mettre à jour la langue de session
            if session.language != result['language']:
                session.language = result['language']
                session.save(update_fields=['language'])

            # 8. Rafraîchir le profil agronomique (toutes les 5 conversations)
            if request.user.is_authenticated:
                msg_count = session.messages.count()
                if msg_count % 10 == 0:
                    try:
                        from apps.chatbot.tasks import refresh_all_agronomic_profiles
                        from apps.chatbot.models import UserAgronomicProfile
                        UserAgronomicProfile.refresh_for_user(request.user)
                    except Exception:
                        pass

            return Response({
                'answer': result['answer'],
                'session_id': str(session.uuid),
                'message_id': assistant_msg.pk,
                'meta': {
                    'intent': result['intent'],
                    'language': result['language'],
                    'provider': result['provider'],
                    'model': result['model'],
                    'response_time_ms': result['response_time_ms'],
                    'confidence': result['confidence'],
                    'context_used': result['context_used'],
                    'session_title': session.title,
                },
                'timestamp': timezone.now().isoformat(),
                'search_enabled': result.get('search_enabled', False),
                'sources': result.get('sources', []),
            })

        except Exception as e:
            return Response(
                {'error': f'Erreur du service IA: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @extend_schema(
        summary="Poser une question publique (sans session / sans sauvegarde)",
        tags=['Assistant IA v2'],
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT}
    )
    @action(detail=False, methods=['post'], url_path='ask-public')
    def ask_public(self, request):
        """POST /api/v2/smart-assistant/ask-public/ — Pour les visiteurs (Sesily AI)"""
        question = request.data.get('question', '').strip()
        search_enabled = request.data.get('search_enabled', False)

        if not question:
            return Response(
                {'error': 'Le champ "question" est requis'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            assistant = _get_smart_assistant()
            # Pas de session, pas de sauvegarde ChatMessage
            result = assistant.ask(
                question=question,
                search_enabled=search_enabled,
                # On peut passer l'historique si le frontend le renvoie, 
                # sinon on reste sans mémoire côté serveur
                chat_history=request.data.get('chat_history', [])
            )

            return Response({
                'answer': result['answer'],
                'sources': result.get('sources', []),
                'search_enabled': result.get('search_enabled', False),
                'timestamp': timezone.now().isoformat(),
                'meta': {
                    'intent': result['intent'],
                    'language': result['language'],
                }
            })
        except Exception as e:
            return Response(
                {'error': f'Erreur IA: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @extend_schema(
        summary="Informations sur le Smart Assistant",
        tags=['Assistant IA v2'],
        responses={200: OpenApiTypes.OBJECT}
    )
    def list(self, request):
        """GET /api/v2/smart-assistant/ — Informations sur le service"""
        return Response({
            'service': 'SmartSaha Assistant Agronome Intelligent',
            'version': '2.0',
            'features': [
                'Mémoire conversationnelle (sessions persistantes)',
                'Détection automatique de langue (FR/EN/MG)',
                'Routage intelligent multi-modèles',
                'Contexte RAG enrichi (parcelle + FOFIFA + FAOSTAT)',
                'Détection d\'intention (plantation, diagnostic, rendement...)',
                'Feedback utilisateur (👍/👎)',
            ],
            'supported_languages': ['fr', 'en', 'mg'],
            'endpoints': {
                'POST /': 'Poser une question',
                'GET /': 'Informations sur le service',
                'GET /sessions/': 'Lister les sessions de chat',
            },
            'timestamp': timezone.now().isoformat(),
        })

    @extend_schema(
        summary="Lister les sessions de chat",
        tags=['Assistant IA v2'],
        operation_id="smart_assistant_list_sessions",
        responses={200: OpenApiTypes.OBJECT}
    )
    @action(detail=False, methods=['get'])
    def sessions(self, request):
        """GET /api/v2/smart-assistant/sessions/ — Liste des sessions"""
        if not request.user.is_authenticated:
            return Response({'sessions': []})
            
        sessions = ChatSession.objects.filter(
            user=request.user, is_active=True
        ).order_by('-updated_at')[:20]

        return Response({
            'quota': self._sesily_quota(request.user) if sesily_client.is_configured() else None,
            'sessions': [
                {
                    'id': str(s.uuid),
                    'title': s.title or 'Sans titre',
                    'language': s.language,
                    'parcel_id': str(s.parcel_id) if s.parcel_id else None,
                    'messages_count': s.messages.count(),
                    'created_at': s.created_at.isoformat(),
                    'updated_at': s.updated_at.isoformat(),
                }
                for s in sessions
            ]
        })

    @extend_schema(
        summary="Historique d'une session de chat",
        tags=['Assistant IA v2'],
        operation_id="smart_assistant_get_session",
        parameters=[
            OpenApiParameter(name='session_uuid', type=OpenApiTypes.UUID, location=OpenApiParameter.PATH)
        ],
        responses={200: OpenApiTypes.OBJECT}
    )
    @action(detail=False, methods=['get'], url_path='sessions/(?P<session_uuid>[^/.]+)')
    def session_detail(self, request, session_uuid=None):
        """GET /api/v2/smart-assistant/sessions/<uuid>/ — Détail session"""
        try:
            if not request.user.is_authenticated:
                 session = ChatSession.objects.get(uuid=session_uuid, user__isnull=True)
            else:
                 session = ChatSession.objects.get(uuid=session_uuid, user=request.user)
        except ChatSession.DoesNotExist:
            return Response(
                {'error': 'Session introuvable'},
                status=status.HTTP_404_NOT_FOUND,
            )

        messages = session.messages.order_by('created_at')

        return Response({
            'session': {
                'id': str(session.uuid),
                'title': session.title,
                'language': session.language,
                'parcel_id': str(session.parcel_id) if session.parcel_id else None,
                'created_at': session.created_at.isoformat(),
            },
            'messages': [
                {
                    'id': msg.pk,
                    'role': msg.role,
                    'content': msg.content,
                    'metadata': msg.metadata,
                    'feedback': self._get_feedback(msg),
                    'created_at': msg.created_at.isoformat(),
                }
                for msg in messages
            ],
        })

    @extend_schema(
        summary="Supprimer une session de chat",
        tags=['Assistant IA v2'],
        parameters=[
            OpenApiParameter(name='session_uuid', type=OpenApiTypes.UUID, location=OpenApiParameter.PATH)
        ],
        responses={204: None}
    )
    @action(detail=False, methods=['delete'], url_path='sessions/(?P<session_uuid>[^/.]+)/delete')
    def delete_session(self, request, session_uuid=None):
        """DELETE /api/v2/smart-assistant/sessions/<uuid>/delete/ — Supprimer session"""
        try:
            if not request.user.is_authenticated:
                 session = ChatSession.objects.get(uuid=session_uuid, user__isnull=True)
            else:
                 session = ChatSession.objects.get(uuid=session_uuid, user=request.user)
            session.is_active = False
            session.save(update_fields=['is_active'])
            return Response(status=status.HTTP_204_NO_CONTENT)
        except ChatSession.DoesNotExist:
            return Response(
                {'error': 'Session introuvable'},
                status=status.HTTP_404_NOT_FOUND,
            )

    @extend_schema(
        summary="Donner un feedback sur une réponse",
        tags=['Assistant IA v2'],
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT}
    )
    @action(detail=False, methods=['post'])
    def feedback(self, request):
        """POST /api/v2/smart-assistant/feedback/ — Feedback sur une réponse"""
        message_id = request.data.get('message_id')
        rating = request.data.get('rating')
        comment = request.data.get('comment', '')

        if not message_id or rating not in (1, 2):
            return Response(
                {'error': 'message_id et rating (1 ou 2) sont requis'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            message = ChatMessage.objects.get(
                pk=message_id,
                role='assistant',
            )
            # Vérifier que l'utilisateur possède la session (si connecté)
            if request.user.is_authenticated and message.session.user != request.user:
                 raise ChatMessage.DoesNotExist
        except ChatMessage.DoesNotExist:
            return Response(
                {'error': 'Message introuvable'},
                status=status.HTTP_404_NOT_FOUND,
            )

        feedback, created = ChatFeedback.objects.update_or_create(
            message=message,
            defaults={'rating': rating, 'comment': comment},
        )

        return Response({
            'success': True,
            'feedback_id': feedback.pk,
            'rating': '👍' if rating == 2 else '👎',
            'created': created,
        })

    # ── Méthodes utilitaires ─────────────────────────────────────────────────

    # ── Sesily AI ─────────────────────────────────────────────────────────
    # Les codes d'erreur sont relus par le frontend pour afficher un message
    # traduit ; `retryable` dit s'il faut proposer un bouton « Réessayer ».
    _SESILY_ERRORS = {
        'invalid':         (status.HTTP_400_BAD_REQUEST, False),
        'busy':            (status.HTTP_409_CONFLICT, False),
        'timeout':         (status.HTTP_504_GATEWAY_TIMEOUT, True),
        'llm_unavailable': (status.HTTP_502_BAD_GATEWAY, True),
        'session_lost':    (status.HTTP_502_BAD_GATEWAY, True),
        'upstream':        (status.HTTP_502_BAD_GATEWAY, True),
    }

    def _create_with_sesily(self, request, question):
        """Envoie la question à Sesily AI et enregistre l'échange."""
        if len(question) > sesily_client.MAX_MESSAGE_LENGTH:
            return Response(
                {'error': 'Message trop long (8000 caractères maximum).',
                 'code': 'invalid', 'retryable': False},
                status=status.HTTP_400_BAD_REQUEST,
            )

        user = request.user
        quota = self._sesily_quota(user)
        if quota['remaining'] == 0:
            return Response(
                {'error': 'Limite de messages Sesily atteinte (offre Gratuite). '
                          'Passez à Pro pour continuer.',
                 'code': 'PLAN_LIMIT_SESILY', 'retryable': False, 'quota': quota},
                status=status.HTTP_403_FORBIDDEN,
            )
        parcel = self._accessible_parcel(user, request.data.get('parcel_id'))
        session = self._find_session(user, request.data.get('session_id'))
        if session is None:
            session = ChatSession.objects.create(user=user, parcel=parcel)
        elif parcel and session.parcel_id != parcel.pk:
            # L'utilisateur a choisi une autre parcelle : la position suivra.
            session.parcel = parcel
            session.save(update_fields=['parcel', 'updated_at'])

        started = timezone.now()
        try:
            context = self._sesily_context(session, request.data.get('crop_name'))
            data = self._ask_sesily(SesilyClient(), session, question, context)
        except SesilyError as e:
            http_status, retryable = self._SESILY_ERRORS.get(
                e.code, (status.HTTP_502_BAD_GATEWAY, True))
            logger.warning('Sesily error for session %s: %s (%s)',
                           session.uuid, e.code, e.message)
            return Response(
                {'error': e.message, 'code': e.code, 'retryable': retryable,
                 'session_id': str(session.uuid)},
                status=http_status,
            )
        elapsed_ms = int((timezone.now() - started).total_seconds() * 1000)

        language = session.language
        try:
            from apps.chatbot.intent_detector import IntentDetector
            language = IntentDetector().detect_language(question) or language
        except Exception:
            pass

        # Les deux messages ne sont enregistrés qu'après une réponse réussie :
        # en cas d'échec, le frontend propose de renvoyer le même message.
        with transaction.atomic():
            ChatMessage.objects.create(session=session, role='user', content=question)
            assistant_msg = ChatMessage.objects.create(
                session=session,
                role='assistant',
                content=data['reply'],
                metadata={
                    'provider': 'sesily',
                    'language': language,
                    'response_time_ms': elapsed_ms,
                    'location': data.get('location'),
                    'profile': data.get('profile') or {},
                    'data_used': data.get('data_used') or {},
                },
            )
            session.auto_title()
            if session.language != language:
                session.language = language
                session.save(update_fields=['language'])

        return Response({
            'answer': data['reply'],
            'session_id': str(session.uuid),
            'message_id': assistant_msg.pk,
            'meta': {
                'intent': None,
                'language': language,
                'provider': 'sesily',
                'model': 'sesily',
                'response_time_ms': elapsed_ms,
                'context_used': bool(data.get('data_used', {}).get('environment')),
                'session_title': session.title,
            },
            'location': data.get('location'),
            'profile': data.get('profile') or {},
            'data_used': data.get('data_used') or {},
            'quota': self._sesily_quota(user),
            'timestamp': timezone.now().isoformat(),
            'search_enabled': False,
            'sources': [],
        })

    @staticmethod
    def _sesily_quota(user):
        """
        Offre Gratuite : SESILY_FREE_MESSAGE_LIMIT réponses Sesily au total, à vie.
        Seules les réponses réussies comptent, y compris dans les conversations
        supprimées (suppression douce), pour que le compteur ne se remette pas à zéro.
        Pro et administrateurs : illimité (remaining = None).
        """
        from django.conf import settings
        if user.is_pro_active() or user.is_staff or getattr(user, 'role', None) == 'ADMIN':
            return {'plan': 'PRO', 'limit': None, 'used': None, 'remaining': None}
        limit = settings.SESILY_FREE_MESSAGE_LIMIT
        used = ChatMessage.objects.filter(
            session__user=user, role='assistant', metadata__provider='sesily').count()
        return {'plan': 'FREE', 'limit': limit, 'used': used,
                'remaining': max(limit - used, 0)}

    @staticmethod
    def _ask_sesily(client, session, question, context=''):
        """
        Pose la question sur la session Sesily de cette conversation.
        Crée la session si besoin, met la position à jour si la parcelle a
        changé, et se rétablit UNE fois si Sesily a perdu la session (404).
        Le contexte SmartSaha (cultures…) précède la question quand Sesily ne
        l'a pas encore reçu : nouvelle session, ou contexte modifié.
        Les timeouts ne sont jamais relancés : la requête peut encore tourner.
        """
        location = SmartAssistantViewSet._session_location(session)

        def start_new_session():
            created = client.create_session(location)
            session.sesily_session_id = created['session_id']
            session.sesily_location = location
            session.sesily_context = ''  # la nouvelle session ne sait rien
            session.save(update_fields=[
                'sesily_session_id', 'sesily_location', 'sesily_context', 'updated_at'])

        def send():
            message = question
            if context and context != session.sesily_context:
                message = SmartAssistantViewSet._with_context(context, question)
            data = client.chat(session.sesily_session_id, message)
            # Contexte mémorisé seulement s'il est vraiment parti (ou vidé).
            delivered = context if (message != question or not context) else session.sesily_context
            if session.sesily_context != delivered:
                session.sesily_context = delivered
                session.save(update_fields=['sesily_context', 'updated_at'])
            return data

        fresh = False
        if not session.sesily_session_id:
            start_new_session()
            fresh = True
        elif location and location != session.sesily_location:
            try:
                client.set_location(session.sesily_session_id, location)
                session.sesily_location = location
                session.save(update_fields=['sesily_location', 'updated_at'])
            except SesilyError as e:
                if e.code != 'session_lost':
                    raise
                start_new_session()
                fresh = True

        try:
            return send()
        except SesilyError as e:
            if e.code != 'session_lost' or fresh:
                raise
        start_new_session()
        return send()

    # Le contexte est écrit en anglais et balisé comme venant de l'application,
    # avec la consigne de répondre dans la langue du message de l'agriculteur.
    _CONTEXT_HEADER = (
        "[Context from the SmartSaha app, not written by the farmer. "
        "Use it as facts about the farm. Reply in the language of the "
        "farmer's message below.]"
    )

    @staticmethod
    def _with_context(context, question):
        message = (f"{SmartAssistantViewSet._CONTEXT_HEADER}\n{context}\n\n"
                   f"Farmer's message:\n{question}")
        # Sesily refuse plus de 8000 caractères : la question passe avant le contexte.
        if len(message) > sesily_client.MAX_MESSAGE_LENGTH:
            return question
        return message

    @staticmethod
    def _sesily_context(session, crop_name=None):
        """
        Faits connus de SmartSaha que Sesily ne peut pas deviner : la parcelle
        et ses cultures (nom, dates, stade), et la culture choisie dans le chat.
        Sesily en déduit les calendriers culturaux et les besoins en eau FAO-56.
        """
        lines = []
        parcel = session.parcel
        if parcel:
            area = parcel.area_ha
            size = f", {round(area, 2):g} ha" if area else ''
            lines.append(f'Field: "{parcel.parcel_name}"{size}.')
            from apps.crops.models import ParcelCrop
            plantings = (ParcelCrop.objects.filter(parcel=parcel)
                         .select_related('crop', 'crop__variety', 'status')
                         .order_by('-planting_date')[:8])
            crops = []
            for pc in plantings:
                name = pc.crop.name
                if pc.crop.variety_id and pc.crop.variety.name:
                    name += f" (variety {pc.crop.variety.name})"
                details = [f"planted {pc.planting_date.isoformat()}"]
                if pc.harvest_date:
                    details.append(f"expected harvest {pc.harvest_date.isoformat()}")
                if pc.status_id:
                    details.append(f"stage {pc.status.name}")
                if pc.area:
                    details.append(f"{pc.area:g} ha")
                crops.append(f"{name} ({', '.join(details)})")
            if crops:
                lines.append('Crops on this field: ' + '; '.join(crops) + '.')
            else:
                lines.append('No crops recorded on this field yet.')
        crop_name = (crop_name or '').strip()
        if crop_name:
            lines.append(f'The farmer selected this crop for the question: {crop_name[:100]}.')
        return '\n'.join(lines)

    @staticmethod
    def _session_location(session):
        """
        Position à donner à Sesily : centre de la parcelle liée, sinon la
        dernière position connue de la conversation (p. ex. des coordonnées
        écrites par l'agriculteur), utile quand une session doit être recréée.
        """
        if session.parcel_id:
            center = session.parcel.get_center()
            if center:
                return {'lat': center['lat'], 'lon': center['lng']}
        last = (session.messages.filter(role='assistant', metadata__provider='sesily')
                .order_by('-created_at').values_list('metadata', flat=True).first())
        loc = (last or {}).get('location')
        if isinstance(loc, dict) and loc.get('lat') is not None and loc.get('lon') is not None:
            return {'lat': loc['lat'], 'lon': loc['lon']}
        return session.sesily_location

    @staticmethod
    def _find_session(user, session_id):
        """Session active appartenant à cet utilisateur, sinon None."""
        if not session_id:
            return None
        try:
            return ChatSession.objects.filter(
                uuid=session_id, user=user, is_active=True).first()
        except (ValueError, DjangoValidationError):
            return None

    @staticmethod
    def _accessible_parcel(user, parcel_id):
        """Parcelle de l'utilisateur (ou toute parcelle pour un admin), sinon None."""
        if not parcel_id:
            return None
        from apps.parcels.models import Parcel
        qs = Parcel.objects.filter(uuid=parcel_id)
        if not (user.is_staff or getattr(user, 'role', None) == 'ADMIN'):
            qs = qs.filter(owner=user)
        try:
            return qs.first()
        except (ValueError, DjangoValidationError):
            return None

    @staticmethod
    def _get_or_create_session(user, session_id=None, parcel_id=None):
        """Récupère une session existante ou en crée une nouvelle."""
        if session_id:
            try:
                session = ChatSession.objects.get(uuid=session_id, user=user, is_active=True)
                session.save(update_fields=['updated_at'])  # Touch
                return session
            except ChatSession.DoesNotExist:
                pass

        # Créer une nouvelle session
        user_obj = user if (user and user.is_authenticated) else None
        kwargs = {'user': user_obj}
        if parcel_id:
            from apps.parcels.models import Parcel
            try:
                kwargs['parcel'] = Parcel.objects.get(uuid=parcel_id)
            except Parcel.DoesNotExist:
                pass

        return ChatSession.objects.create(**kwargs)

    @staticmethod
    def _get_feedback(message):
        """Récupère le feedback d'un message si existant."""
        if message.role != 'assistant':
            return None
        try:
            fb = message.feedback
            return {'rating': fb.rating, 'comment': fb.comment}
        except ChatFeedback.DoesNotExist:
            return None


# ══════════════════════════════════════════════════════════════════════════════
# KnowledgeBaseAdminViewSet — CRUD base de connaissances Sesily (admin only)
# ══════════════════════════════════════════════════════════════════════════════
class IsAdminOrStaff(IsAuthenticated):
    def has_permission(self, request, view):
        return super().has_permission(request, view) and (
            request.user.is_staff or getattr(request.user, 'role', None) == 'ADMIN'
        )


class KnowledgeBaseAdminViewSet(viewsets.ViewSet):
    """
    CRUD de la base de connaissances Sesily AI — accès admin uniquement.
    GET    /api/v2/knowledge-base/          → liste (filtres: category, status, search)
    POST   /api/v2/knowledge-base/          → créer
    GET    /api/v2/knowledge-base/{id}/     → détail
    PUT    /api/v2/knowledge-base/{id}/     → modifier
    DELETE /api/v2/knowledge-base/{id}/     → supprimer
    POST   /api/v2/knowledge-base/{id}/publish/   → publier
    POST   /api/v2/knowledge-base/{id}/unpublish/ → mettre en brouillon
    GET    /api/v2/knowledge-base/stats/    → statistiques
    """
    permission_classes = [IsAdminOrStaff]

    CATEGORY_CHOICES = [c[0] for c in KnowledgeEntry.CATEGORY_CHOICES]

    def _serialize(self, entry: KnowledgeEntry) -> dict:
        return {
            'id':         entry.pk,
            'title':      entry.title,
            'category':   entry.category,
            'category_label': entry.get_category_display(),
            'content':    entry.content,
            'crops':      entry.crops,
            'region':     entry.region,
            'language':   entry.language,
            'status':     entry.status,
            'created_by': entry.created_by.get_full_name() or entry.created_by.email if entry.created_by else None,
            'created_at': entry.created_at.isoformat(),
            'updated_at': entry.updated_at.isoformat(),
        }

    def list(self, request):
        qs = KnowledgeEntry.objects.select_related('created_by').order_by('-updated_at')
        category = request.query_params.get('category', '').strip()
        status_f = request.query_params.get('status', '').strip().upper()
        search   = request.query_params.get('search', '').strip()
        if category and category in self.CATEGORY_CHOICES:
            qs = qs.filter(category=category)
        if status_f in ('DRAFT', 'PUBLISHED'):
            qs = qs.filter(status=status_f)
        if search:
            from django.db.models import Q
            qs = qs.filter(Q(title__icontains=search) | Q(content__icontains=search))
        return Response({'count': qs.count(), 'results': [self._serialize(e) for e in qs[:100]]})

    def create(self, request):
        title    = (request.data.get('title') or '').strip()
        content  = (request.data.get('content') or '').strip()
        category = request.data.get('category', 'general')
        if not title or not content:
            return Response({'error': 'title et content sont requis'}, status=status.HTTP_400_BAD_REQUEST)
        if category not in self.CATEGORY_CHOICES:
            return Response({'error': f'category invalide. Choix: {self.CATEGORY_CHOICES}'}, status=400)
        entry = KnowledgeEntry.objects.create(
            title=title, content=content, category=category,
            crops=request.data.get('crops', []),
            region=request.data.get('region', ''),
            language=request.data.get('language', 'fr'),
            status=request.data.get('status', 'DRAFT'),
            created_by=request.user,
        )
        return Response(self._serialize(entry), status=status.HTTP_201_CREATED)

    def retrieve(self, request, pk=None):
        from django.shortcuts import get_object_or_404
        entry = get_object_or_404(KnowledgeEntry, pk=pk)
        return Response(self._serialize(entry))

    def update(self, request, pk=None):
        from django.shortcuts import get_object_or_404
        entry = get_object_or_404(KnowledgeEntry, pk=pk)
        fields = ['title', 'content', 'category', 'crops', 'region', 'language', 'status']
        for field in fields:
            if field in request.data:
                setattr(entry, field, request.data[field])
        entry.save()
        return Response(self._serialize(entry))

    def destroy(self, request, pk=None):
        from django.shortcuts import get_object_or_404
        entry = get_object_or_404(KnowledgeEntry, pk=pk)
        entry.delete()
        return Response(status=status.HTTP_204_NO_CONTENT)

    @action(detail=True, methods=['post'])
    def publish(self, request, pk=None):
        from django.shortcuts import get_object_or_404
        entry = get_object_or_404(KnowledgeEntry, pk=pk)
        entry.status = 'PUBLISHED'
        entry.save(update_fields=['status'])
        return Response(self._serialize(entry))

    @action(detail=True, methods=['post'])
    def unpublish(self, request, pk=None):
        from django.shortcuts import get_object_or_404
        entry = get_object_or_404(KnowledgeEntry, pk=pk)
        entry.status = 'DRAFT'
        entry.save(update_fields=['status'])
        return Response(self._serialize(entry))

    @action(detail=False, methods=['get'])
    def stats(self, request):
        from django.db.models import Count
        total     = KnowledgeEntry.objects.count()
        published = KnowledgeEntry.objects.filter(status='PUBLISHED').count()
        draft     = total - published
        by_cat    = list(
            KnowledgeEntry.objects.values('category')
            .annotate(count=Count('id'))
            .order_by('-count')
        )
        return Response({
            'total': total, 'published': published, 'draft': draft,
            'by_category': by_cat,
        })

    @action(detail=False, methods=['post'], url_path='import-source')
    def import_source(self, request):
        """
        POST /api/v2/knowledge-base/import-source/
        Extrait et structure le contenu d'une source externe.
        Retourne une liste d'entrées proposées (non sauvegardées).

        Body (multipart/form-data) :
          type  : pdf | excel | docx | url | image | text
          file  : fichier (pour pdf, excel, docx, image)
          url   : URL (pour url)
          text  : texte brut (pour text)
        """
        from apps.chatbot.import_service import ImportService, KBImportError

        source_type = (request.data.get('type') or '').strip().lower()
        valid_types = {'pdf', 'excel', 'docx', 'url', 'image', 'text'}
        if source_type not in valid_types:
            return Response(
                {'error': f"Type invalide. Choix : {', '.join(sorted(valid_types))}"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        service = ImportService()
        try:
            file = request.FILES.get('file')
            url  = (request.data.get('url') or '').strip()
            text = (request.data.get('text') or '').strip()

            if source_type in ('pdf', 'excel', 'docx', 'image') and not file:
                return Response({'error': 'Fichier requis pour ce type de source.'}, status=400)
            if source_type == 'url' and not url:
                return Response({'error': 'URL requise.'}, status=400)
            if source_type == 'text' and not text:
                return Response({'error': 'Texte requis.'}, status=400)

            raw_content = service.extract_text(
                source_type, file=file, url=url, text=text
            )
            entries = service.structure_with_ai(raw_content, source_type=source_type)

        except KBImportError as e:
            return Response({'error': str(e)}, status=status.HTTP_422_UNPROCESSABLE_ENTITY)
        except Exception as e:
            logger.exception("Erreur inattendue lors de l'import KB")
            return Response({'error': f"Erreur interne : {e}"}, status=500)

        return Response({
            'entries':     entries,
            'count':       len(entries),
            'raw_length':  len(raw_content),
            'source_type': source_type,
        })

    @action(detail=False, methods=['post'], url_path='import-confirm')
    def import_confirm(self, request):
        """
        POST /api/v2/knowledge-base/import-confirm/
        Sauvegarde en masse les entrées validées par l'admin.

        Body (JSON) :
          entries : liste de dicts { title, category, content, crops, region, language, status }
        """
        from apps.chatbot.import_service import VALID_CATEGORIES

        entries_data = request.data.get('entries', [])
        if not isinstance(entries_data, list) or not entries_data:
            return Response({'error': 'entries doit être une liste non vide.'}, status=400)

        created_objects = []
        errors = []

        for i, item in enumerate(entries_data):
            title   = str(item.get('title', '')).strip()
            content = str(item.get('content', '')).strip()
            if not title or not content:
                errors.append(f"Entrée #{i + 1} : title et content sont requis.")
                continue

            category = str(item.get('category', 'general')).lower()
            if category not in VALID_CATEGORIES:
                category = 'general'

            language = str(item.get('language', 'fr')).lower()
            if language not in ('fr', 'en', 'mg'):
                language = 'fr'

            entry_status = str(item.get('status', 'DRAFT')).upper()
            if entry_status not in ('DRAFT', 'PUBLISHED'):
                entry_status = 'DRAFT'

            crops = item.get('crops', [])
            if not isinstance(crops, list):
                crops = []

            created_objects.append(KnowledgeEntry(
                title=title,
                category=category,
                content=content,
                crops=[str(c).strip().lower() for c in crops if str(c).strip()],
                region=str(item.get('region', '')).strip(),
                language=language,
                status=entry_status,
                created_by=request.user,
            ))

        if created_objects:
            KnowledgeEntry.objects.bulk_create(created_objects)

        return Response({
            'imported': len(created_objects),
            'skipped':  len(errors),
            'errors':   errors,
        }, status=status.HTTP_201_CREATED)


# ══════════════════════════════════════════════════════════════════════════════
# 1. AgriAssistantViewSet — OpenRouter (SimpleAIClient) — LEGACY
# ══════════════════════════════════════════════════════════════════════════════
@extend_schema(tags=['Assistant IA'])
class AgriAssistantViewSet(viewsets.ViewSet):
    """
    ViewSet complet pour l'assistant agronome (OpenRouter).
    Le client IA est instancié à la première requête, pas au démarrage.
    """

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._ai_client = None

    @property
    def ai_client(self):
        if self._ai_client is None:
            self._ai_client = SimpleAIClient()
        return self._ai_client

    @extend_schema(
        summary="Poser une question (OpenRouter)",
        tags=['Assistant IA'],
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT}
    )
    def create(self, request):
        """POST /api/v2/assistant/ — Pose une question"""
        question = request.data.get('question', '').strip()
        if not question:
            return Response(
                {'error': 'Le champ "question" est requis'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        max_tokens = request.data.get('max_tokens', 1000)
        temperature = request.data.get('temperature', 0.7)

        try:
            reponse = self.ai_client.ask(question)
            return Response({
                'id': f"chat_{int(timezone.now().timestamp())}",
                'question': question,
                'reponse': reponse,
                'timestamp': timezone.now().isoformat(),
                'metadata': {'max_tokens': max_tokens, 'temperature': temperature},
            })
        except Exception as e:
            return Response(
                {'error': f'Erreur du service IA: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @extend_schema(
        summary="Informations sur le service (OpenRouter)",
        tags=['Assistant IA'],
        responses={200: OpenApiTypes.OBJECT}
    )
    def list(self, request):
        """GET /api/v2/assistant/ — Informations sur le service"""
        return Response({
            'service': 'Assistant Agronome Expert Madagascar',
            'version': '2.0',
            'description': 'Service IA pour conseils agricoles adaptés à Madagascar',
            'endpoints': {
                'POST /': 'Poser une question',
                'GET /status/': 'Statut du service',
                'POST /batch_ask/': 'Questions multiples (max 5)',
            },
            'timestamp': timezone.now().isoformat(),
        })

    @extend_schema(
        summary="Statut du service OpenRouter",
        tags=['Assistant IA'],
        responses={200: OpenApiTypes.OBJECT}
    )
    @action(detail=False, methods=['get'])
    def status(self, request):
        """GET /api/v2/assistant/status/"""
        return Response({
            'status': 'operational',
            'timestamp': timezone.now().isoformat(),
            'models_available': len(self.ai_client.models),
        })

    @extend_schema(
        summary="Questions multiples (OpenRouter)",
        tags=['Assistant IA'],
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT}
    )
    @action(detail=False, methods=['post'])
    def batch_ask(self, request):
        """POST /api/v2/assistant/batch_ask/ — Questions multiples"""
        questions = request.data.get('questions', [])

        if not isinstance(questions, list) or len(questions) == 0:
            return Response(
                {'error': 'Le champ "questions" doit être une liste non vide'},
                status=status.HTTP_400_BAD_REQUEST,
            )
        if len(questions) > 5:
            return Response(
                {'error': 'Maximum 5 questions par requête'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        reponses = []
        for question in questions:
            if isinstance(question, str) and question.strip():
                try:
                    reponse = self.ai_client.ask(question.strip())
                    reponses.append({'question': question, 'reponse': reponse, 'status': 'success'})
                except Exception as e:
                    reponses.append({'question': question, 'reponse': None, 'status': 'error', 'error': str(e)})

        return Response({
            'batch_id': f"batch_{int(timezone.now().timestamp())}",
            'results': reponses,
            'timestamp': timezone.now().isoformat(),
        })


# ══════════════════════════════════════════════════════════════════════════════
# 2. GeminiAssistantViewSet — Google Gemini (RobustGeminiClient) — LEGACY
# ══════════════════════════════════════════════════════════════════════════════
@extend_schema(tags=['Assistant IA'])
class GeminiAssistantViewSet(viewsets.ViewSet):
    """ViewSet pour l'assistant agronome avec Gemini."""

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        self._ai_client = None

    @property
    def ai_client(self):
        if self._ai_client is None:
            self._ai_client = RobustGeminiClient()
        return self._ai_client

    @extend_schema(
        summary="Poser une question (Gemini)",
        tags=['Assistant IA'],
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT}
    )
    def create(self, request):
        """POST /api/v2/gemini-assistant/"""
        question = request.data.get('question', '').strip()
        if not question:
            return Response(
                {'error': 'Le champ "question" est requis'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            reponse = self.ai_client.ask(question)
            return Response({
                'success': True,
                'question': question,
                'reponse': reponse,
                'timestamp': timezone.now().isoformat(),
            })
        except Exception as e:
            return Response(
                {'error': f'Erreur du service: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    @extend_schema(
        summary="Informations sur le service (Gemini)",
        tags=['Assistant IA'],
        responses={200: OpenApiTypes.OBJECT}
    )
    def list(self, request):
        """GET /api/v2/gemini-assistant/"""
        return Response({
            'service': 'Assistant Agronome Gemini',
            'provider': 'Google Gemini',
            'model': 'gemini-2.0-flash',
            'timestamp': timezone.now().isoformat(),
        })


# ══════════════════════════════════════════════════════════════════════════════
# 3. MistralAssistantViewSet — Mistral AI (public) — LEGACY
# ══════════════════════════════════════════════════════════════════════════════
@extend_schema(tags=['Assistant IA'])
class MistralAssistantViewSet(viewsets.ViewSet):
    """ViewSet public pour Mistral — aucune authentification requise."""
    permission_classes = [AllowAny]

    def __init__(self, **kwargs):
        super().__init__(**kwargs)
        try:
            self._agent_client = MistralAgentClient()
            self._error_message = None
        except Exception as e:
            self._agent_client = None
            self._error_message = f'Client non disponible: {str(e)}'

    @extend_schema(
        summary="Poser une question (Mistral Public)",
        tags=['Assistant IA'],
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT}
    )
    def create(self, request):
        """POST /api/v2/mistral-assistant/"""
        question = request.data.get('question', '').strip()
        if not question:
            return Response(
                {'error': 'Le champ "question" est requis'},
                status=status.HTTP_400_BAD_REQUEST,
            )

        if not self._agent_client:
            return Response({
                'success': False,
                'question': question,
                'reponse': self._error_message or 'Service temporairement indisponible',
                'fallback': True,
                'timestamp': timezone.now().isoformat(),
            })

        try:
            reponse = self._agent_client.ask(question)
            return Response({
                'success': True,
                'question': question,
                'reponse': reponse,
                'timestamp': timezone.now().isoformat(),
            })
        except Exception as e:
            return Response({
                'success': False,
                'question': question,
                'reponse': self._get_fallback_response(question),
                'error': str(e),
                'fallback': True,
                'timestamp': timezone.now().isoformat(),
            })

    @extend_schema(
        summary="Informations sur le service (Mistral)",
        tags=['Assistant IA'],
        responses={200: OpenApiTypes.OBJECT}
    )
    def list(self, request):
        """GET /api/v2/mistral-assistant/"""
        available = self._agent_client and self._agent_client.mistral_available
        return Response({
            'service': 'Assistant Agronome Mistral',
            'provider': 'Mistral AI',
            'status': 'actif' if available else 'inactif',
            'authentication': 'aucune requise',
            'usage': 'POST avec {"question": "votre question"}',
            'timestamp': timezone.now().isoformat(),
        })

    @staticmethod
    def _get_fallback_response(question: str) -> str:
        """Réponses de fallback quand l'API ne répond pas."""
        fallbacks = {
            'riz': 'À Madagascar, plantez le riz en novembre-décembre. Rendement moyen: 2-4 tonnes/ha.',
            'maïs': 'Maïs: plantation octobre-novembre. Cycle 90-120 jours. Rendement: 1.5-3 tonnes/ha.',
            'manioc': 'Manioc: tolérant aux sols pauvres. Rendement: 10-20 tonnes/ha.',
            'haricot': 'Haricot: fixe l\'azote. Bonne rotation avec céréales.',
            'pomme de terre': 'Pomme de terre: altitude >1000m. Plantation août-septembre. Rendement: 15-25 t/ha.',
        }
        q_lower = question.lower()
        for key, response in fallbacks.items():
            if key in q_lower:
                return f'Mode basique - {response}'
        return f'Service IA temporairement indisponible. Question reçue: {question[:100]}'


# ══════════════════════════════════════════════════════════════════════════════
# 4. AgronomyAssistantAPIView — Mistral RAG avec contexte parcel — LEGACY
# ══════════════════════════════════════════════════════════════════════════════
@extend_schema(tags=['Assistant IA'])
class AgronomyAssistantAPIView(APIView):
    """
    POST /api/agronomy/
    Appel Mistral RAG avec contexte parcel + modules utilisateur.
    Authentification via session cookie (héritée de settings.py).
    """
    permission_classes = [IsAuthenticated]

    @extend_schema(
        summary="Assistant Agronome RAG (Mistral avec contexte)",
        tags=['Assistant IA'],
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT}
    )
    def post(self, request):
        try:
            question = request.data.get('question')
            if not question:
                return Response(
                    {'error': 'Aucune question fournie.'},
                    status=status.HTTP_400_BAD_REQUEST,
                )

            question_type = request.data.get('question_type', 'general')
            parcel_id = request.data.get('parcel_id')
            crop_name = request.data.get('crop_name')
            user_modules = request.data.get('user_modules', {})

            # Tentative avec Mistral RAG avec fallback vers Gemini
            rag_client = _get_mistral_rag()

            if not getattr(rag_client, 'mistral_available', False):
                from apps.chatbot.services import RobustGeminiClient
                print("Basculement preventif vers Gemini (Mistral indisponible)")
                answer = RobustGeminiClient().ask(question)
                provider = "Gemini (Fallback)"
            else:
                try:
                    answer = rag_client.ask(
                        question=question,
                        parcel_uuid=parcel_id,
                        user_modules=user_modules,
                        knowledge_query=question,
                        crop_name=crop_name,
                    )
                    provider = "Mistral"
                    if "Erreur API Mistral" in answer:
                         raise Exception("Mistral RAG Error")
                except Exception as e:
                    print(f"Erreur Mistral RAG: {e}. Basculement vers Gemini.")
                    from apps.chatbot.services import RobustGeminiClient
                    answer = RobustGeminiClient().ask(question)
                    provider = "Gemini (Fallback)"

            return Response({
                'answer': answer,
                'meta': {
                    'question_type': question_type,
                    'parcel_id': parcel_id,
                    'crop_name': crop_name,
                    'modules': user_modules,
                    'provider': provider
                },
            }, status=status.HTTP_200_OK)

        except Exception as e:
            return Response(
                {'error': f'Erreur interne: {str(e)}'},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )


# ══════════════════════════════════════════════════════════════════════════════
# 5. Vues HTML / JSON legacy — conservées pour rétrocompatibilité
# ══════════════════════════════════════════════════════════════════════════════
def assistant_agronome_page(request):
    """GET /assistant-agronome/ — Page HTML assistant."""
    return render(request, 'assistant_agronome.html')


@csrf_exempt
def assistant_agronome_api(request):
    """POST /api/assistant-agronome/ — Endpoint JSON CSRF-exempt (legacy)."""
    if request.method != 'POST':
        return JsonResponse({'error': 'Méthode non autorisée'}, status=405)

    try:
        payload = json.loads(request.body)
    except json.JSONDecodeError:
        return JsonResponse({'error': 'Payload JSON invalide'}, status=400)

    question = payload.get('question')
    question_type = payload.get('question_type')
    parcel_id = payload.get('parcel_id')
    crop_name = payload.get('crop_name')
    user_modules = payload.get('user_modules', {})

    if not question or not question_type:
        return JsonResponse({'error': 'Champs obligatoires manquants'}, status=400)

    response = _get_mistral_rag().ask(
        question=question,
        parcel_uuid=parcel_id,
        user_modules=user_modules,
    )
    return JsonResponse(response, safe=False)
