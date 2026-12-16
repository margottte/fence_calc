from rest_framework import mixins, permissions, viewsets

from ..models import Estimate, PriceItem
from .serializers import EstimateSerializer, PriceItemSerializer


class StaffWriteOrReadOnly(permissions.BasePermission):
    def has_permission(self, request, view):
        if request.method in permissions.SAFE_METHODS:
            return True
        return bool(request.user and request.user.is_staff)


class PriceItemViewSet(viewsets.ModelViewSet):
    queryset = PriceItem.objects.all()
    serializer_class = PriceItemSerializer
    permission_classes = [permissions.IsAuthenticated, StaffWriteOrReadOnly]


class EstimateViewSet(
    mixins.CreateModelMixin,
    mixins.ListModelMixin,
    mixins.RetrieveModelMixin,
    mixins.DestroyModelMixin,
    viewsets.GenericViewSet,
):
    """Обновления нет намеренно: смета фиксирует цены на момент расчёта."""

    queryset = Estimate.objects.prefetch_related("lines")
    serializer_class = EstimateSerializer
