from rest_framework import serializers
from apps.tenders.models import Tender, TenderOffer


class TenderOfferSerializer(serializers.ModelSerializer):
    seller_name = serializers.SerializerMethodField()

    class Meta:
        model = TenderOffer
        fields = ['id', 'tender', 'seller', 'seller_name', 'unit_price', 'quantity', 'message', 'status', 'created_at']
        read_only_fields = ['tender', 'seller', 'status', 'created_at']

    def get_seller_name(self, obj):
        return obj.seller.get_full_name() or obj.seller.username


class TenderSerializer(serializers.ModelSerializer):
    offers_count = serializers.IntegerField(read_only=True)
    is_open = serializers.BooleanField(read_only=True)

    class Meta:
        model = Tender
        fields = [
            'id', 'reference', 'created_by', 'product', 'product_name',
            'volume', 'target_price', 'quality_criteria', 'deadline',
            'offers_count', 'status', 'is_open', 'created_at', 'updated_at'
        ]
        read_only_fields = ['id', 'reference', 'created_by', 'created_at', 'updated_at']