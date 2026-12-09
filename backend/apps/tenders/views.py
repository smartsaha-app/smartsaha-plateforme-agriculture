from rest_framework import viewsets, status, permissions
from rest_framework.decorators import action
from rest_framework.response import Response
from drf_spectacular.utils import extend_schema
from apps.tenders.models import Tender, TenderOffer
from apps.tenders.serializers import TenderSerializer, TenderOfferSerializer


@extend_schema(tags=['Marketplace Pro (Appels d\'offres)'])
class TenderViewSet(viewsets.ModelViewSet):
    serializer_class = TenderSerializer
    permission_classes = [permissions.IsAuthenticated]

    def get_queryset(self):
        if getattr(self, 'swagger_fake_view', False):
            return Tender.objects.none()
        queryset = Tender.objects.all()
        if self.request.query_params.get('mine') == 'true':
            queryset = queryset.filter(created_by=self.request.user)
        status_param = self.request.query_params.get('status')
        if status_param:
            queryset = queryset.filter(status=status_param.upper())
        return queryset

    def perform_create(self, serializer):
        serializer.save(created_by=self.request.user)

    def _check_owner(self, tender):
        return tender.created_by == self.request.user

    def update(self, request, *args, **kwargs):
        if not self._check_owner(self.get_object()):
            return Response({'error': "Seul le créateur peut modifier l'appel d'offres"}, status=status.HTTP_403_FORBIDDEN)
        return super().update(request, *args, **kwargs)

    def destroy(self, request, *args, **kwargs):
        if not self._check_owner(self.get_object()):
            return Response({'error': "Seul le créateur peut supprimer l'appel d'offres"}, status=status.HTTP_403_FORBIDDEN)
        return super().destroy(request, *args, **kwargs)

    @action(detail=True, methods=['post'])
    def close(self, request, pk=None):
        tender = self.get_object()
        if not self._check_owner(tender):
            return Response({'error': "Seul le créateur peut clôturer l'appel d'offres"}, status=status.HTTP_403_FORBIDDEN)
        tender.status = 'CLOSED'
        tender.save()
        return Response(TenderSerializer(tender).data)

    @action(detail=True, methods=['get', 'post'])
    def offers(self, request, pk=None):
        tender = self.get_object()

        if request.method == 'GET':
            # Le créateur voit toutes les offres, un vendeur seulement la sienne
            offers = tender.offers.all()
            if not self._check_owner(tender):
                offers = offers.filter(seller=request.user)
            return Response(TenderOfferSerializer(offers, many=True).data)

        # POST : soumettre une offre
        if tender.created_by == request.user:
            return Response({'error': "Vous ne pouvez pas répondre à votre propre appel d'offres"}, status=status.HTTP_400_BAD_REQUEST)
        if not tender.is_open:
            return Response({'error': "Cet appel d'offres est clôturé"}, status=status.HTTP_400_BAD_REQUEST)
        if tender.offers.filter(seller=request.user).exists():
            return Response({'error': "Vous avez déjà soumis une offre"}, status=status.HTTP_400_BAD_REQUEST)

        serializer = TenderOfferSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        serializer.save(tender=tender, seller=request.user)
        return Response(serializer.data, status=status.HTTP_201_CREATED)