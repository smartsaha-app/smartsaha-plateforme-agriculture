"""
apps/users/views.py
-------------------
Vues d'authentification : signup, login, Google OAuth, reset password.
"""
import secrets
import random
from django.conf import settings
from django.contrib.auth.tokens import PasswordResetTokenGenerator
from django.core.mail import send_mail
from django.core.cache import cache
from django.utils.encoding import force_bytes, force_str
from django.utils.http import urlsafe_base64_encode, urlsafe_base64_decode
from rest_framework import generics, status, viewsets, permissions, filters
from rest_framework.decorators import action
from rest_framework.authtoken.models import Token
from rest_framework.response import Response
from rest_framework.views import APIView
from rest_framework_simplejwt.tokens import RefreshToken
from rest_framework.parsers import MultiPartParser, FormParser
import threading
import logging

logger = logging.getLogger(__name__)


from drf_spectacular.utils import extend_schema, extend_schema_view, OpenApiParameter, OpenApiTypes

from apps.core.mixins import BaseModelViewSet, CacheInvalidationMixin
from apps.users.models import User, Photo, Favorite
from apps.users.serializers import (
    UserSerializer, UserSignupSerializer, UserLoginSerializer,
    FarmerDirectorySerializer, MobileSignupSerializer,
    PhotoSerializer, FavoriteSerializer,
)

from google.oauth2 import id_token
from google.auth.transport import requests
from django.utils.decorators import method_decorator


RESET_CODE_TTL      = 1800   # validité du code : 30 min
RESET_MAX_ATTEMPTS  = 5      # essais max avant blocage
RESET_RESEND_DELAY  = 60     # délai minimum entre 2 envois (secondes)

token_generator = PasswordResetTokenGenerator()


# ────────────────────────────────────────────────
# Users
# ────────────────────────────────────────────────

@extend_schema_view(
    list=extend_schema(tags=['Utilisateurs']),
    retrieve=extend_schema(tags=['Utilisateurs']),
    create=extend_schema(tags=['Utilisateurs']),
    update=extend_schema(tags=['Utilisateurs']),
    partial_update=extend_schema(tags=['Utilisateurs']),
    destroy=extend_schema(tags=['Utilisateurs']),
)
class UserViewSet(CacheInvalidationMixin, BaseModelViewSet):
    queryset           = User.objects.all().prefetch_related('organisations_created')
    serializer_class   = UserSerializer
    permission_classes = [permissions.IsAuthenticated]
    cache_prefix       = 'user'


# ────────────────────────────────────────────────
# Auth
# ────────────────────────────────────────────────

@extend_schema(tags=['Authentification'], summary="Inscription nouvel utilisateur")
class SignupView(generics.CreateAPIView):
    queryset           = User.objects.all()
    serializer_class   = UserSignupSerializer
    permission_classes = []


@extend_schema(tags=['Authentification'])
class LoginView(APIView):
    permission_classes = []

    @extend_schema(
        summary="Authentification Utilisateur",
        tags=['Authentification'],
        request=UserLoginSerializer,
        responses={200: UserSerializer} # Simplifié pour la doc
    )
    def post(self, request, *args, **kwargs):
        serializer = UserLoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.validated_data['user']
        
        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)
        refresh_token = str(refresh)

        response = Response({
            'user': {
                'uuid':       str(user.uuid),
                'username':   user.username,
                'email':      user.email,
                'first_name': user.first_name,
                'last_name':  user.last_name,
                'role':       user.role,
                'is_staff':   user.is_staff,
                'spaces':     user.get_spaces(),
                'kyc_status': user.kyc_status,
            },
        }, status=status.HTTP_200_OK)

        # Retrieve SIMPLE_JWT settings
        sjwt_settings = getattr(settings, 'SIMPLE_JWT', {})
        access_cookie_name = sjwt_settings.get('AUTH_COOKIE', 'access_token')
        refresh_cookie_name = sjwt_settings.get('REFRESH_COOKIE', 'refresh_token')

        samesite_policy = 'None' if not settings.DEBUG else 'Lax'

        response.set_cookie(
            access_cookie_name,
            access_token,
            httponly=True,
            secure=not settings.DEBUG,
            samesite=samesite_policy,
            max_age=60*60*24*7  # 7 jours
        )
        response.set_cookie(
            refresh_cookie_name,
            refresh_token,
            httponly=True,
            secure=not settings.DEBUG,
            samesite=samesite_policy,
            max_age=60*60*24*7
        )
        response.set_cookie(
            'is_logged_in',
            'true',
            httponly=False,  # Accessible par le JS pour savoir si l'utilisateur est connecté
            secure=not settings.DEBUG,
            samesite=samesite_policy,
            max_age=60*60*24*7
        )
        return response


@extend_schema(tags=['Authentification'])
class LogoutView(APIView):
    permission_classes = [permissions.AllowAny]

    @extend_schema(
        summary="Déconnexion Utilisateur",
        tags=['Authentification'],
        request=None,
        responses={200: OpenApiTypes.OBJECT}
    )
    def post(self, request):
        response = Response({'message': 'Déconnecté avec succès'}, status=status.HTTP_200_OK)
        # On supprime les cookies
        sjwt_settings = getattr(settings, 'SIMPLE_JWT', {})
        access_cookie_name = sjwt_settings.get('AUTH_COOKIE', 'access_token')
        refresh_cookie_name = sjwt_settings.get('REFRESH_COOKIE', 'refresh_token')
        
        samesite_policy = 'None' if not settings.DEBUG else 'Lax'
        response.delete_cookie(access_cookie_name, samesite=samesite_policy)
        response.delete_cookie(refresh_cookie_name, samesite=samesite_policy)
        response.delete_cookie('is_logged_in', samesite=samesite_policy)
        return response


@extend_schema(tags=['Authentification'])
class ForgotPasswordView(APIView):
    permission_classes = []
    authentication_classes = []

    @extend_schema(
        summary="Mot de passe oublié",
        tags=['Authentification'],
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT}
    )
    def post(self, request):
        email = (request.data.get('email') or '').strip().lower()
        if not email:
            return Response({'error': 'EMAIL_REQUIRED'}, status=status.HTTP_400_BAD_REQUEST)

        user = User.objects.filter(email__iexact=email).first()

        if user is None:
            return Response({'error': 'EMAIL_NOT_FOUND'}, status=status.HTTP_404_NOT_FOUND)

        if not user.is_active:
            return Response({'error': 'ACCOUNT_INACTIVE'}, status=status.HTTP_403_FORBIDDEN)

        cache_key    = f'pwd_reset_{email}'
        attempts_key = f'pwd_reset_attempts_{email}'
        cooldown_key = f'pwd_reset_cooldown_{email}'

        # Trop tôt pour renvoyer un code ?
        # cache.add() ne crée la clé que si elle n'existe pas : renvoie False sinon.
        if not cache.add(cooldown_key, 1, timeout=RESET_RESEND_DELAY):
            return Response(
                {'error': 'TOO_MANY_REQUESTS', 'retry_after': RESET_RESEND_DELAY},
                status=status.HTTP_429_TOO_MANY_REQUESTS,
            )

        code = f"{secrets.randbelow(900000) + 100000}"

        try:
            cache.set(cache_key, code, timeout=RESET_CODE_TTL)
            cache.delete(attempts_key)  # nouveau code = compteur d'essais remis à zéro
            send_mail(
                subject="Code de réinitialisation de votre mot de passe - SmartSaha",
                message=(
                    f"Bonjour,\n\nVotre code de vérification pour réinitialiser "
                    f"votre mot de passe est : {code}\n\n"
                    f"Ce code expirera dans {RESET_CODE_TTL // 60} minutes."
                ),
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=False,
            )
        except Exception:
            logger.exception("Échec d'envoi du code de reset pour %s", email)
            cache.delete(cache_key)
            cache.delete(cooldown_key)  # l'envoi a échoué : on autorise un nouvel essai
            return Response({'error': 'SEND_FAILED'}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

        return Response(
            {
                'message': 'CODE_SENT',
                'expires_in': RESET_CODE_TTL,
                'resend_in': RESET_RESEND_DELAY,
            },
            status=status.HTTP_200_OK,
        )


@extend_schema(tags=['Authentification'])
class ResetPasswordView(APIView):
    permission_classes = []

    @extend_schema(
        summary="Réinitialisation du mot de passe via OTP",
        tags=['Authentification'],
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT}
    )
    def post(self, request):
        email   = (request.data.get('email') or '').strip().lower()
        code    = str(request.data.get('code') or '').strip()
        new_pw  = request.data.get('new_password')
        conf_pw = request.data.get('confirm_password')

        if not all([email, code, new_pw, conf_pw]):
            return Response({'error': 'Tous les champs sont requis'}, status=400)
        if new_pw != conf_pw:
            return Response({'error': 'Les mots de passe ne correspondent pas'}, status=400)
        if len(new_pw) < 8:
            return Response({'error': 'Minimum 8 caractères'}, status=400)

        cache_key    = f'pwd_reset_{email}'
        attempts_key = f'pwd_reset_attempts_{email}'
        cooldown_key = f'pwd_reset_cooldown_{email}'

        cached_code = cache.get(cache_key)
        if not cached_code:
            return Response({'error': 'CODE_EXPIRED'}, status=400)

        # Déjà bloqué ?
        attempts = cache.get(attempts_key, 0)
        if attempts >= RESET_MAX_ATTEMPTS:
            cache.delete(cache_key)  # le code est invalidé : il faut en redemander un
            return Response({'error': 'TOO_MANY_ATTEMPTS'}, status=status.HTTP_429_TOO_MANY_REQUESTS)

        if str(cached_code) != code:
            cache.add(attempts_key, 0, timeout=RESET_CODE_TTL)
            attempts = cache.incr(attempts_key)
            left = RESET_MAX_ATTEMPTS - attempts

            if left <= 0:
                cache.delete(cache_key)
                return Response({'error': 'TOO_MANY_ATTEMPTS'}, status=status.HTTP_429_TOO_MANY_REQUESTS)

            return Response({'error': 'CODE_INVALID', 'attempts_left': left}, status=400)

        user = User.objects.filter(email__iexact=email, is_active=True).first()
        if not user:
            return Response({'error': 'Utilisateur introuvable'}, status=400)

        user.set_password(new_pw)
        user.save()

        # Nettoyage complet après usage
        cache.delete_many([cache_key, attempts_key, cooldown_key])

        try:
            send_mail(
                subject="Confirmation de modification de mot de passe - SmartSaha",
                message="Bonjour,\n\nNous vous confirmons que le mot de passe de votre compte SmartSaha a été modifié avec succès.\n\nSi vous n'êtes pas à l'origine de cette action, veuillez nous contacter immédiatement.\n\nL'équipe SmartSaha",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
        except Exception:
            pass

        return Response({'message': 'Mot de passe réinitialisé avec succès'})


@extend_schema(tags=['Authentification'])
class ChangePasswordView(APIView):
    permission_classes = [permissions.IsAuthenticated]

    @extend_schema(
        summary="Changement de mot de passe (utilisateur connecté)",
        tags=['Authentification'],
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT}
    )
    def post(self, request):
        new_pw  = request.data.get('new_password')
        conf_pw = request.data.get('confirm_password')

        if not new_pw or not conf_pw:
            return Response({'error': 'Tous les champs sont requis'}, status=400)
        if new_pw != conf_pw:
            return Response({'error': 'Les mots de passe ne correspondent pas'}, status=400)
        if len(new_pw) < 8:
            return Response({'error': 'Le mot de passe doit contenir au moins 8 caractères'}, status=400)

        user = request.user
        user.set_password(new_pw)
        user.save()

        try:
            send_mail(
                subject="Confirmation de modification de mot de passe - SmartSaha",
                message=f"Bonjour {user.first_name or user.username},\n\nNous vous confirmons que le mot de passe de votre compte SmartSaha a été modifié avec succès.\n\nSi vous n'êtes pas à l'origine de cette action, veuillez nous contacter immédiatement.\n\nL'équipe SmartSaha",
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[user.email],
                fail_silently=True,
            )
        except Exception:
            pass

        return Response({'message': 'Mot de passe modifié avec succès'})


@extend_schema(tags=['Authentification'])
class GoogleLoginView(APIView):
    permission_classes = []
    GOOGLE_CLIENT_ID   = "186820827638-9915pmkfj0s6ch5tdrc73vakoep2vlsd.apps.googleusercontent.com"

    @extend_schema(
        summary="Connexion avec Google OAuth",
        tags=['Authentification'],
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT}
    )
    def post(self, request, *args, **kwargs):
        token_from_front = request.data.get('token')
        role_from_front = request.data.get('role')
        
        if not token_from_front:
            return Response({'error': 'Token missing'}, status=400)
            
        try:
            idinfo = id_token.verify_oauth2_token(
                token_from_front, requests.Request(), self.GOOGLE_CLIENT_ID
            )
            email = idinfo.get('email')
            if not email:
                return Response({'error': 'Email not provided by Google'}, status=400)

            # Vérification de l'existence de l'utilisateur avant création
            user_exists = User.objects.filter(email=email).exists()
            
            if not user_exists:
                if not role_from_front:
                    return Response({'error': 'Role is required for new accounts'}, status=400)
                
                valid_roles = [c[0] for c in User.ROLE_CHOICES]
                if role_from_front not in valid_roles:
                    return Response({'error': 'Invalid role provided'}, status=400)

            user, _ = User.objects.get_or_create(
                email=email,
                defaults={
                    'username':   email,
                    'first_name': idinfo.get('given_name', ''),
                    'last_name':  idinfo.get('family_name', ''),
                    'password':   secrets.token_urlsafe(16),
                    'role':       role_from_front,
                }
            )
            refresh = RefreshToken.for_user(user)
            access_token = str(refresh.access_token)
            refresh_token = str(refresh)
            
            response = Response({
                'user': {
                    'uuid':       str(user.uuid),
                    'username':   user.username,
                    'email':      user.email,
                    'first_name': user.first_name,
                    'last_name':  user.last_name,
                    'role':       user.role,
                    'is_staff':   user.is_staff,
                    'spaces':     user.get_spaces(),
                    'kyc_status': user.kyc_status,
                },
            })

            sjwt_settings = getattr(settings, 'SIMPLE_JWT', {})
            access_cookie_name = sjwt_settings.get('AUTH_COOKIE', 'access_token')
            refresh_cookie_name = sjwt_settings.get('REFRESH_COOKIE', 'refresh_token')

            samesite_policy = 'None' if not settings.DEBUG else 'Lax'

            response.set_cookie(
                access_cookie_name,
                access_token,
                httponly=True,
                secure=not settings.DEBUG,
                samesite=samesite_policy,
                max_age=60*60*24*7  # 7 jours
            )
            response.set_cookie(
                refresh_cookie_name,
                refresh_token,
                httponly=True,
                secure=not settings.DEBUG,
                samesite=samesite_policy,
                max_age=60*60*24*7
            )
            response.set_cookie(
                'is_logged_in',
                'true',
                httponly=False,
                secure=not settings.DEBUG,
                samesite=samesite_policy,
                max_age=60*60*24*7
            )
            return response
        except ValueError:
            return Response({'error': 'Invalid Google token'}, status=400)


# ────────────────────────────────────────────────
# Auth Mobile (OTP)
# ────────────────────────────────────────────────

def send_otp_email(email, code):
    """
    Envoie le code OTP par email en arrière-plan (Asynchrone).
    """
    logger.info(f"Tentative d'envoi OTP pour {email}")

    def _send():
        subject = "Votre code de vérification SmartSaha"
        message = f"Votre code de vérification est : {code}\n\nCe code expirera dans 10 minutes."
        try:
            send_mail(
                subject=subject,
                message=message,
                from_email=settings.DEFAULT_FROM_EMAIL,
                recipient_list=[email],
                fail_silently=False,
            )
            logger.info(f"Succès : OTP envoyé à {email} (Backend: {settings.EMAIL_BACKEND})")
        except Exception as e:
            logger.error(f"Erreur d'envoi OTP pour {email} : {str(e)}")

    # On lance l'envoi dans un thread séparé
    thread = threading.Thread(target=_send)
    thread.start()
    return True

@extend_schema(tags=['Authentification Mobile'])
class GenerateOTPView(APIView):
    authentication_classes = []
    permission_classes = []

    @extend_schema(
        summary="Générer un code OTP (Email)",
        tags=['Authentification Mobile'],
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT}
    )
    def post(self, request):
        username = request.data.get('username')
        if not username:
            return Response({'error': 'username est requis'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Récupération de l'utilisateur pour obtenir son email
        try:
            user = User.objects.get(username=username)
            if not user.email:
                return Response({'error': "Cet utilisateur n'a pas d'adresse email associée."}, status=status.HTTP_400_BAD_REQUEST)
        except User.DoesNotExist:
            return Response({'error': 'Utilisateur introuvable avec ce nom d\'utilisateur.'}, status=status.HTTP_404_NOT_FOUND)

        # Générer un code à 6 chiffres
        code = f"{random.randint(100000, 999999)}"
        
        # Stocker dans le cache pour 5 minutes (300 secondes)
        cache_key = f'otp_{username}'
        cache.set(cache_key, code, timeout=300)
        
        # Envoyer par email
        success = send_otp_email(user.email, code)
        
        if success:
            return Response({'message': f'Code OTP envoyé avec succès à {user.email}.'}, status=status.HTTP_200_OK)
        else:
            return Response({'error': "Échec de l'envoi de l'email. Veuillez réessayer plus tard."}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

@extend_schema(tags=['Authentification Mobile'])
class VerifyOTPView(APIView):
    authentication_classes = []
    permission_classes = []

    @extend_schema(
        summary="Vérifier le code OTP",
        tags=['Authentification Mobile'],
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT}
    )
    def post(self, request):
        username = request.data.get('username')
        code = request.data.get('code')
        
        if not username or not code:
            return Response({'error': 'username et code sont requis'}, status=status.HTTP_400_BAD_REQUEST)
        
        cache_key = f'otp_{username}'
        cached_code = cache.get(cache_key)
        
        if not cached_code or str(cached_code) != str(code):
            return Response({'error': 'Code OTP invalide ou expiré'}, status=status.HTTP_400_BAD_REQUEST)
        
        # Le code est bon, on le retire du cache
        cache.delete(cache_key)
        
        # Récupération de l'utilisateur
        try:
            user = User.objects.get(username=username)
        except User.DoesNotExist:
            return Response({'error': 'Utilisateur introuvable.'}, status=status.HTTP_404_NOT_FOUND)
        
        # Si on identifie par OTP, on peut considérer qu'au moins l'accès est validé
        # On pourrait aussi vérifier user.is_active ici
        
        if not user.is_phone_verified:
            user.is_phone_verified = True
            user.save()
            
        # Génération des tokens JWT
        refresh = RefreshToken.for_user(user)
        access_token = str(refresh.access_token)
        refresh_token = str(refresh)
        
        response = Response({
            'message': 'Authentification réussie',
            'user': {
                'id': user.uuid,
                'phone_number': user.phone_number,
                'is_phone_verified': user.is_phone_verified,
                'role': user.role,
                'spaces': user.get_spaces(),
            }
        }, status=status.HTTP_200_OK)
        
        # Configuration des cookies HttpOnly
        sjwt_settings = getattr(settings, 'SIMPLE_JWT', {})
        access_cookie_name = sjwt_settings.get('AUTH_COOKIE', 'access_token')
        refresh_cookie_name = sjwt_settings.get('REFRESH_COOKIE', 'refresh_token')
        
        samesite_policy = 'None' if not settings.DEBUG else 'Lax'
        
        response.set_cookie(
            key=access_cookie_name,
            value=access_token,
            httponly=True,
            secure=not settings.DEBUG,
            samesite=samesite_policy,
            max_age=60*60*24*7
        )
        response.set_cookie(
            key=refresh_cookie_name,
            value=refresh_token,
            httponly=True,
            secure=not settings.DEBUG,
            samesite=samesite_policy,
            max_age=60*60*24*7
        )
        # On ajoute également le flag is_logged_in pour la cohérence avec le Web
        response.set_cookie(
            'is_logged_in',
            'true',
            httponly=False,
            secure=not settings.DEBUG,
            samesite=samesite_policy,
            max_age=60*60*24*7
        )
        
        return response


# ────────────────────────────────────────────────
# Inscription Mobile (OTP à l'inscription seulement)
# ────────────────────────────────────────────────

@extend_schema(tags=['Authentification Mobile'])
class MobileSignupView(APIView):
    """
    Inscription mobile : crée un compte INACTIF et envoie un OTP par email.
    Le compte sera activé après vérification du code via MobileVerifySignupView.
    """
    authentication_classes = []
    permission_classes = []

    @extend_schema(
        summary="Inscription Mobile (création de compte + envoi OTP)",
        tags=['Authentification Mobile'],
        request=MobileSignupSerializer,
        responses={201: OpenApiTypes.OBJECT}
    )
    def post(self, request):
        serializer = MobileSignupSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        user = serializer.save()  # compte créé avec is_active=False

        # Générer et stocker un code OTP (TTL 10 min)
        code = f"{random.randint(100000, 999999)}"
        cache_key = f'otp_signup_{user.username}'
        cache.set(cache_key, code, timeout=600)

        # Envoyer l'OTP par email (Asynchrone via Threading)
        send_otp_email(user.email, code)

        return Response({
            'message': f'Compte créé. Un code de vérification est en cours d\'envoi à {user.email}.',
            'username': user.username,
            'email':    user.email,
        }, status=status.HTTP_201_CREATED)


@extend_schema(tags=['Authentification Mobile'])
class MobileVerifySignupView(APIView):
    """
    Vérifie le code OTP d'inscription.
    Si valide : active le compte et retourne les tokens JWT.
    """
    authentication_classes = []
    permission_classes = []

    @extend_schema(
        summary="Vérification OTP d'inscription mobile (activation du compte)",
        tags=['Authentification Mobile'],
        request=OpenApiTypes.OBJECT,
        responses={200: OpenApiTypes.OBJECT}
    )
    def post(self, request):
        username = request.data.get('username')
        code     = request.data.get('code')

        if not username or not code:
            return Response(
                {'error': 'username et code sont requis'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Vérification du code OTP (clé spécifique à l'inscription)
        cache_key   = f'otp_signup_{username}'
        cached_code = cache.get(cache_key)

        if not cached_code or str(cached_code) != str(code):
            return Response(
                {'error': 'Code OTP invalide ou expiré'},
                status=status.HTTP_400_BAD_REQUEST
            )

        # Code correct : invalider le cache
        cache.delete(cache_key)

        # Récupérer l'utilisateur (peut être inactif)
        try:
            user = User.objects.get(username=username, is_active=False)
        except User.DoesNotExist:
            return Response(
                {'error': 'Utilisateur introuvable ou déjà activé.'},
                status=status.HTTP_404_NOT_FOUND
            )

        # Activer le compte
        user.is_active = True
        user.is_phone_verified = True
        user.save()

        # Générer les tokens JWT
        refresh       = RefreshToken.for_user(user)
        access_token  = str(refresh.access_token)
        refresh_token = str(refresh)

        response = Response({
            'message': 'Compte activé avec succès.',
            'user': {
                'uuid':       str(user.uuid),
                'username':   user.username,
                'email':      user.email,
                'first_name': user.first_name,
                'last_name':  user.last_name,
                'role':       user.role,
                'is_staff':   user.is_staff,
                'spaces':     user.get_spaces(),
            },
        }, status=status.HTTP_200_OK)

        # Poser les cookies HttpOnly (même logique que LoginView)
        sjwt_settings      = getattr(settings, 'SIMPLE_JWT', {})
        access_cookie_name = sjwt_settings.get('AUTH_COOKIE', 'access_token')
        refresh_cookie_name = sjwt_settings.get('REFRESH_COOKIE', 'refresh_token')
        samesite_policy    = 'None' if not settings.DEBUG else 'Lax'

        response.set_cookie(
            access_cookie_name, access_token,
            httponly=True, secure=not settings.DEBUG,
            samesite=samesite_policy, max_age=60*60*24*7
        )
        response.set_cookie(
            refresh_cookie_name, refresh_token,
            httponly=True, secure=not settings.DEBUG,
            samesite=samesite_policy, max_age=60*60*24*7
        )
        response.set_cookie(
            'is_logged_in', 'true',
            httponly=False, secure=not settings.DEBUG,
            samesite=samesite_policy, max_age=60*60*24*7
        )
        return response


# ────────────────────────────────────────────────
# Farmer Directory
# ────────────────────────────────────────────────

@extend_schema_view(
    list=extend_schema(tags=['Découverte (Discovery)']),
    retrieve=extend_schema(tags=['Découverte (Discovery)']),
)
class FarmerDirectoryViewSet(viewsets.ReadOnlyModelViewSet):
    """
    Annuaire de découverte des agriculteurs.
    Retourne uniquement les utilisateurs sans espace organisation
    (ni créateurs d'organisation, ni leaders de groupe).
    """
    serializer_class   = FarmerDirectorySerializer
    permission_classes = [permissions.IsAuthenticated]
    filter_backends    = [filters.SearchFilter]
    search_fields      = ['username', 'first_name', 'last_name']
    lookup_field       = 'uuid'

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return User.objects.none()
            
        return (
            User.objects
            .filter(is_staff=False)
            # Exclure les créateurs d'organisation
            .exclude(organisations_created__isnull=False)
            # Exclure les leaders actifs de groupe
            .exclude(
                group_memberships__role__role_type='LEADER',
                group_memberships__status='ACTIVE',
            )
            # Exclure l'utilisateur connecté
            .exclude(uuid=self.request.user.uuid)
            .distinct()
        )



#PFP photo upload
class PhotoViewSet(viewsets.ModelViewSet):
    serializer_class = PhotoSerializer
    permission_classes = [permissions.IsAuthenticated]
    parser_classes = [MultiPartParser, FormParser]

    def get_queryset(self):
        return Photo.objects.filter(user=self.request.user)

    def perform_create(self, serializer):
        serializer.save(user=self.request.user)


#favorites
class FavoriteViewSet(viewsets.ModelViewSet):
    serializer_class = FavoriteSerializer
    permission_classes = [permissions.IsAuthenticated]
    http_method_names = ['get', 'post', 'delete', 'head', 'options']
    pagination_class = None

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Favorite.objects.none()
        return (
            Favorite.objects
            .filter(user=self.request.user)
            .select_related('product')
            .order_by('-id')
        )

    @action(detail=False, methods=['post'], url_path='toggle')
    def toggle(self, request):
        product_id = request.data.get('product')
        if not product_id:
            return Response({'error': 'product requis'}, status=status.HTTP_400_BAD_REQUEST)

        fav = Favorite.objects.filter(user=request.user, product_id=product_id).first()
        if fav:
            fav.delete()
            return Response({'is_favorite': False}, status=status.HTTP_200_OK)

        Favorite.objects.create(user=request.user, product_id=product_id)
        return Response({'is_favorite': True}, status=status.HTTP_201_CREATED)