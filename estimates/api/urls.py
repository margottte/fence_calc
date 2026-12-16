from rest_framework.routers import DefaultRouter

from .views import EstimateViewSet, PriceItemViewSet

router = DefaultRouter()
router.register("prices", PriceItemViewSet)
router.register("estimates", EstimateViewSet)

urlpatterns = router.urls
