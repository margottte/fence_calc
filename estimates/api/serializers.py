from rest_framework import serializers

from ..models import Estimate, EstimateLine, PriceItem
from ..services.estimates import create_estimate
from ..services.spec import Spec, SpecError


class PriceItemSerializer(serializers.ModelSerializer):
    class Meta:
        model = PriceItem
        fields = ["id", "code", "name", "unit", "category", "price"]


class LineSerializer(serializers.ModelSerializer):
    amount = serializers.DecimalField(max_digits=14, decimal_places=2, read_only=True)

    class Meta:
        model = EstimateLine
        fields = ["name", "unit", "category", "quantity", "price", "amount"]


class EstimateSerializer(serializers.ModelSerializer):
    spec = serializers.JSONField()
    lines = LineSerializer(many=True, read_only=True)

    class Meta:
        model = Estimate
        fields = ["id", "customer", "spec", "delivery", "discount", "total", "created_at", "lines"]
        read_only_fields = ["delivery", "discount", "total", "created_at"]

    def create(self, validated_data):
        try:
            return create_estimate(
                Spec.from_dict(validated_data["spec"]), validated_data.get("customer", "")
            )
        except SpecError as error:
            raise serializers.ValidationError({"spec": [str(error)]}) from error
