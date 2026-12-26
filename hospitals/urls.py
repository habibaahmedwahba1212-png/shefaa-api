from rest_framework.routers import DefaultRouter

from .views import DoctorViewSet, HospitalViewSet, SpecialtyViewSet

router = DefaultRouter()
router.register('doctors', DoctorViewSet, basename='doctor')
router.register('specialties', SpecialtyViewSet, basename='specialty')
router.register('hospitals', HospitalViewSet, basename='hospital')

urlpatterns = router.urls