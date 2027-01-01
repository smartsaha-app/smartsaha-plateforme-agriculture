"""
Tests de l'intégration Sesily AI (aucun appel réseau : Sesily est simulé).

    venv\\Scripts\\python manage.py test apps.chatbot.test_sesily --settings=config.settings.testing
"""
from unittest import mock

import requests
from django.core.cache import cache
from django.test import TestCase, override_settings
from rest_framework.test import APIClient
from rest_framework.throttling import ScopedRateThrottle

import datetime

from apps.chatbot.models import ChatMessage, ChatSession
from apps.crops.models import Crop, ParcelCrop, StatusCrop
from apps.chatbot.sesily_client import LLM_FAILURE_PREFIX, SesilyClient, SesilyError
from apps.parcels.models import Parcel
from apps.users.models import User

URL = '/api/v2/smart-assistant/'
SQUARE = [  # petit carré autour de (-19.0, 47.0)
    {'lat': -19.001, 'lng': 46.999, 'order': 0},
    {'lat': -19.001, 'lng': 47.001, 'order': 1},
    {'lat': -18.999, 'lng': 47.001, 'order': 2},
    {'lat': -18.999, 'lng': 46.999, 'order': 3},
]


class FakeSesily:
    """Imite l'API Sesily : sessions en mémoire, historique par session."""

    def __init__(self):
        self.sessions = {}
        self.calls = []
        self.chat_error = None
        self.created = 0

    def create_session(self, location=None):
        self.created += 1
        sid = f'sid-{self.created}'
        self.sessions[sid] = {'location': location, 'history': []}
        self.calls.append(('create', location))
        return {'session_id': sid, 'location': location}

    def set_location(self, sid, location):
        self.calls.append(('set_location', sid, location))
        if sid not in self.sessions:
            raise SesilyError('session_lost', 'Unknown session', 404)
        self.sessions[sid]['location'] = location
        return {}

    def chat(self, sid, message):
        self.calls.append(('chat', sid, message))
        if self.chat_error:
            raise self.chat_error
        if sid not in self.sessions:
            raise SesilyError('session_lost', 'Unknown session', 404)
        history = self.sessions[sid]['history']
        history.append(message)
        return {
            'reply': f'**Réponse {len(history)}** à : {message}',
            'location': self.sessions[sid]['location'],
            'profile': {},
            'data_used': {'environment': ['season']},
        }

    def count(self, kind):
        return sum(1 for c in self.calls if c[0] == kind)


@override_settings(SESILY_API_URL='https://sesily.test', SESILY_TIMEOUT=190)
class SesilyChatEndpointTests(TestCase):
    def setUp(self):
        self.fake = FakeSesily()
        patcher = mock.patch('apps.chatbot.views.SesilyClient', return_value=self.fake)
        patcher.start()
        self.addCleanup(patcher.stop)

        self.alice = User.objects.create_user(
            email='alice@test.mg', username='alice', password='x', role='AGRICULTEUR')
        self.bob = User.objects.create_user(
            email='bob@test.mg', username='bob', password='x', role='AGRICULTEUR')
        self.parcel = Parcel.objects.create(owner=self.alice, parcel_name='Rizière', points=SQUARE)
        self.api = APIClient()
        self.api.force_authenticate(self.alice)

    def ask(self, question, **extra):
        return self.api.post(URL, {'question': question, **extra}, format='json')

    def test_requires_login(self):
        resp = APIClient().post(URL, {'question': 'Bonjour'}, format='json')
        self.assertEqual(resp.status_code, 401)
        self.assertEqual(self.fake.calls, [])

    def test_first_message_sends_parcel_location_and_saves_exchange(self):
        resp = self.ask('Dois-je irriguer ?', parcel_id=str(self.parcel.uuid))

        self.assertEqual(resp.status_code, 200, resp.content)
        self.assertIn('Réponse 1', resp.data['answer'])
        _, location = self.fake.calls[0]
        self.assertAlmostEqual(location['lat'], -19.0, places=2)
        self.assertAlmostEqual(location['lon'], 47.0, places=2)

        session = ChatSession.objects.get(uuid=resp.data['session_id'])
        self.assertEqual(session.user, self.alice)
        self.assertEqual(session.sesily_session_id, 'sid-1')
        self.assertEqual(list(session.messages.values_list('role', flat=True)),
                         ['user', 'assistant'])
        # L'identifiant Sesily ne sort jamais vers le navigateur.
        self.assertNotIn('sid-1', resp.content.decode())

    def test_follow_up_reuses_the_same_sesily_session(self):
        first = self.ask('Je cultive du maïs.')
        second = self.ask('Et cette semaine ?', session_id=first.data['session_id'])

        self.assertEqual(second.status_code, 200)
        self.assertIn('Réponse 2', second.data['answer'])
        self.assertEqual(self.fake.count('create'), 1)

    def test_lost_session_is_recovered_once_transparently(self):
        first = self.ask('Bonjour')
        self.fake.sessions.clear()  # Sesily a redémarré

        resp = self.ask('Toujours là ?', session_id=first.data['session_id'])

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(self.fake.count('create'), 2)
        session = ChatSession.objects.get(uuid=first.data['session_id'])
        self.assertEqual(session.sesily_session_id, 'sid-2')

    def test_another_users_conversation_is_never_reused(self):
        alices = self.ask('Mon secret agronomique', parcel_id=str(self.parcel.uuid))

        bob_api = APIClient()
        bob_api.force_authenticate(self.bob)
        resp = bob_api.post(URL, {
            'question': 'Que disait Alice ?',
            'session_id': alices.data['session_id'],
            'parcel_id': str(self.parcel.uuid),
        }, format='json')

        self.assertEqual(resp.status_code, 200)
        self.assertNotEqual(resp.data['session_id'], alices.data['session_id'])
        bob_session = ChatSession.objects.get(uuid=resp.data['session_id'])
        self.assertEqual(bob_session.user, self.bob)
        self.assertNotEqual(bob_session.sesily_session_id, 'sid-1')
        # Bob ne reçoit pas non plus la position de la parcelle d'Alice.
        self.assertIsNone(bob_session.parcel)
        self.assertEqual(self.fake.calls[-2], ('create', None))

    def test_changing_parcel_updates_location(self):
        first = self.ask('Bonjour')
        resp = self.ask('Et ici ?', session_id=first.data['session_id'],
                        parcel_id=str(self.parcel.uuid))

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(self.fake.count('set_location'), 1)
        self.assertEqual(self.fake.count('create'), 1)

    def test_timeout_is_not_retried_and_nothing_is_saved(self):
        self.fake.chat_error = SesilyError('timeout', 'trop long')

        resp = self.ask('Question lente')

        self.assertEqual(resp.status_code, 504)
        self.assertEqual(resp.data['code'], 'timeout')
        self.assertTrue(resp.data['retryable'])
        self.assertEqual(self.fake.count('chat'), 1)
        self.assertEqual(ChatMessage.objects.count(), 0)

    def test_busy_session_returns_409_without_retry_button(self):
        self.fake.chat_error = SesilyError('busy', 'still answering', 409)

        resp = self.ask('Encore ?')

        self.assertEqual(resp.status_code, 409)
        self.assertFalse(resp.data['retryable'])

    def test_llm_failure_is_an_error_not_an_answer(self):
        self.fake.chat_error = SesilyError('llm_unavailable', LLM_FAILURE_PREFIX)

        resp = self.ask('Bonjour')

        self.assertEqual(resp.status_code, 502)
        self.assertEqual(resp.data['code'], 'llm_unavailable')
        self.assertEqual(ChatMessage.objects.count(), 0)

    def test_message_too_long_is_rejected_before_calling_sesily(self):
        resp = self.ask('a' * 8001)

        self.assertEqual(resp.status_code, 400)
        self.assertEqual(self.fake.calls, [])

    def test_rate_limit_per_user(self):
        cache_settings = {'default': {'BACKEND': 'django.core.cache.backends.locmem.LocMemCache'}}
        with override_settings(CACHES=cache_settings), \
                mock.patch.object(ScopedRateThrottle, 'THROTTLE_RATES', {'sesily': '2/hour'}), \
                mock.patch('rest_framework.throttling.SimpleRateThrottle.cache', cache):
            cache.clear()
            codes = [self.ask(f'Question {i}').status_code for i in range(3)]

        self.assertEqual(codes, [200, 200, 429])


@override_settings(SESILY_API_URL='https://sesily.test', SESILY_TIMEOUT=190)
class SesilyCropContextTests(TestCase):
    """Les cultures connues de SmartSaha sont transmises à Sesily, une fois."""

    def setUp(self):
        self.fake = FakeSesily()
        patcher = mock.patch('apps.chatbot.views.SesilyClient', return_value=self.fake)
        patcher.start()
        self.addCleanup(patcher.stop)

        self.user = User.objects.create_user(
            email='farmer@test.mg', username='farmer', password='x', role='AGRICULTEUR')
        self.parcel = Parcel.objects.create(owner=self.user, parcel_name='cafe1', points=SQUARE)
        crop = Crop.objects.create(owner=self.user, name='cafe')
        fruiting = StatusCrop.objects.create(name='Fruiting', description='')
        ParcelCrop.objects.create(
            parcel=self.parcel, crop=crop, area=0.1, status=fruiting,
            planting_date=datetime.date(2026, 3, 12),
            harvest_date=datetime.date(2027, 1, 16))
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def ask(self, question, **extra):
        return self.api.post(URL, {'question': question, **extra}, format='json')

    def sent_messages(self):
        return [c[2] for c in self.fake.calls if c[0] == 'chat']

    def test_first_message_carries_parcel_crops(self):
        resp = self.ask('Dois-je irriguer ?', parcel_id=str(self.parcel.uuid))

        self.assertEqual(resp.status_code, 200)
        sent = self.sent_messages()[0]
        self.assertIn('Context from the SmartSaha app', sent)
        self.assertIn('Reply in the language of the farmer', sent)
        self.assertIn('Field: "cafe1"', sent)
        self.assertIn('cafe (planted 2026-03-12, expected harvest 2027-01-16, stage Fruiting', sent)
        self.assertTrue(sent.endswith("Farmer's message:\nDois-je irriguer ?"))
        # L'historique garde le texte de l'agriculteur, sans le contexte.
        saved = ChatMessage.objects.get(role='user')
        self.assertEqual(saved.content, 'Dois-je irriguer ?')

    def test_context_is_not_repeated_on_follow_up(self):
        first = self.ask('Bonjour', parcel_id=str(self.parcel.uuid))
        self.ask('Et demain ?', session_id=first.data['session_id'],
                 parcel_id=str(self.parcel.uuid))

        self.assertEqual(self.sent_messages()[1], 'Et demain ?')

    def test_context_is_resent_to_a_recreated_session(self):
        first = self.ask('Bonjour', parcel_id=str(self.parcel.uuid))
        self.fake.sessions.clear()  # Sesily a redémarré

        self.ask('Toujours là ?', session_id=first.data['session_id'],
                 parcel_id=str(self.parcel.uuid))

        self.assertIn('cafe (planted', self.sent_messages()[-1])

    def test_context_is_resent_when_selected_crop_changes(self):
        first = self.ask('Bonjour', parcel_id=str(self.parcel.uuid))
        self.ask('Et le maïs ?', session_id=first.data['session_id'],
                 parcel_id=str(self.parcel.uuid), crop_name='maïs')

        last = self.sent_messages()[-1]
        self.assertIn('The farmer selected this crop for the question: maïs.', last)

    def test_failed_answer_keeps_context_for_next_try(self):
        self.fake.chat_error = SesilyError('timeout', 'trop long')
        self.ask('Bonjour', parcel_id=str(self.parcel.uuid))
        self.fake.chat_error = None

        self.ask('Bonjour', session_id=ChatSession.objects.get().uuid,
                 parcel_id=str(self.parcel.uuid))

        self.assertIn('cafe (planted', self.sent_messages()[-1])

    def test_no_parcel_and_no_crop_means_plain_message(self):
        self.ask('Bonjour')

        self.assertEqual(self.sent_messages()[0], 'Bonjour')

    def test_long_question_is_sent_without_context(self):
        question = 'a' * 7990
        resp = self.ask(question, parcel_id=str(self.parcel.uuid))

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(self.sent_messages()[0], question)
        # Pas envoyé : il doit partir avec le message suivant.
        self.ask('Et donc ?', session_id=resp.data['session_id'],
                 parcel_id=str(self.parcel.uuid))
        self.assertIn('cafe (planted', self.sent_messages()[-1])


@override_settings(SESILY_API_URL='https://sesily.test', SESILY_FREE_MESSAGE_LIMIT=2)
class SesilyFreePlanLimitTests(TestCase):
    """Offre Gratuite : 2 réponses Sesily au total, puis passage à Pro."""

    def setUp(self):
        self.fake = FakeSesily()
        patcher = mock.patch('apps.chatbot.views.SesilyClient', return_value=self.fake)
        patcher.start()
        self.addCleanup(patcher.stop)
        self.user = User.objects.create_user(
            email='free@test.mg', username='free', password='x', role='AGRICULTEUR')
        self.api = APIClient()
        self.api.force_authenticate(self.user)

    def ask(self, question='Bonjour', **extra):
        return self.api.post(URL, {'question': question, **extra}, format='json')

    def test_third_message_requires_pro_and_does_not_call_sesily(self):
        first, second = self.ask(), self.ask()
        self.assertEqual(first.data['quota']['remaining'], 1)
        self.assertEqual(second.data['quota']['remaining'], 0)
        calls_before = len(self.fake.calls)

        third = self.ask()

        self.assertEqual(third.status_code, 403)
        self.assertEqual(third.data['code'], 'PLAN_LIMIT_SESILY')
        self.assertFalse(third.data['retryable'])
        self.assertEqual(len(self.fake.calls), calls_before)

    def test_failed_answers_do_not_use_the_quota(self):
        self.fake.chat_error = SesilyError('timeout', 'trop long')
        self.ask()
        self.ask()
        self.fake.chat_error = None

        resp = self.ask()

        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.data['quota']['remaining'], 1)

    def test_deleting_conversations_does_not_reset_the_quota(self):
        self.ask()
        self.ask()
        for session in ChatSession.objects.filter(user=self.user):
            self.api.delete(f'/api/v2/smart-assistant/sessions/{session.uuid}/delete/')

        self.assertEqual(self.ask().status_code, 403)

    def test_pro_users_are_unlimited(self):
        self.user.plan = 'PRO'
        self.user.plan_expires_at = None
        self.user.save()

        codes = [self.ask().status_code for _ in range(4)]

        self.assertEqual(codes, [200] * 4)
        self.assertIsNone(self.ask().data['quota']['remaining'])

    def test_expired_pro_falls_back_to_free_limit(self):
        from django.utils import timezone
        self.ask()
        self.ask()
        self.user.plan = 'PRO'
        self.user.plan_expires_at = timezone.now() - datetime.timedelta(days=1)
        self.user.save()

        self.assertEqual(self.ask().status_code, 403)

    def test_admins_are_unlimited(self):
        admin = User.objects.create_user(
            email='admin@test.mg', username='admin', password='x', role='ADMIN')
        self.api.force_authenticate(admin)

        codes = [self.ask().status_code for _ in range(3)]

        self.assertEqual(codes, [200] * 3)

    def test_quota_is_shown_when_opening_the_chat(self):
        self.ask()

        resp = self.api.get('/api/v2/smart-assistant/sessions/')

        self.assertEqual(resp.data['quota'], {'plan': 'FREE', 'limit': 2, 'used': 1, 'remaining': 1})


class SesilyClientTests(TestCase):
    """Traduction des réponses HTTP de Sesily en SesilyError."""

    def setUp(self):
        self.client_ = SesilyClient(base_url='https://sesily.test', timeout=190)

    def respond(self, status_code, json_body=None, text=''):
        resp = mock.Mock(status_code=status_code, text=text)
        if json_body is None:
            resp.json.side_effect = ValueError('not json')
        else:
            resp.json.return_value = json_body
        return mock.patch('apps.chatbot.sesily_client.requests.request', return_value=resp)

    def assert_code(self, code):
        with self.assertRaises(SesilyError) as ctx:
            self.client_.chat('sid', 'Bonjour')
        self.assertEqual(ctx.exception.code, code)

    def test_ok(self):
        with self.respond(200, {'reply': 'Salama', 'location': None}):
            self.assertEqual(self.client_.chat('sid', 'Bonjour')['reply'], 'Salama')

    def test_chat_uses_long_timeout(self):
        with self.respond(200, {'reply': 'ok'}) as req:
            self.client_.chat('sid', 'Bonjour')
        self.assertEqual(req.call_args.kwargs['timeout'], 190)

    def test_llm_failure_with_200(self):
        with self.respond(200, {'reply': LLM_FAILURE_PREFIX + ' Please try again.'}):
            self.assert_code('llm_unavailable')

    def test_404_means_session_lost(self):
        with self.respond(404, {'error': 'Unknown session'}):
            self.assert_code('session_lost')

    def test_409_busy(self):
        with self.respond(409, {'error': 'busy'}):
            self.assert_code('busy')

    def test_non_json_proxy_error(self):
        with self.respond(502, None, '<html>Bad Gateway</html>'):
            self.assert_code('upstream')

    def test_timeout(self):
        with mock.patch('apps.chatbot.sesily_client.requests.request',
                        side_effect=requests.Timeout()):
            self.assert_code('timeout')
