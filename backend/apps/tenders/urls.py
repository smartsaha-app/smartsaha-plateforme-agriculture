from django.urls import path, include
from rest_framework.routers import DefaultRouter
from apps.tenders.views import TenderViewSet

router = DefaultRouter()
router.register(r'tenders', TenderViewSet, basename='tender')

urlpatterns = [
    path('', include(router.urls)),
]