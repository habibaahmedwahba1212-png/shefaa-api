from datetime import datetime, timedelta

from django.utils import timezone
from rest_framework import filters, viewsets
from rest_framework.decorators import action
from rest_framework.response import Response

from .models import Doctor, Hospital, Specialty
from .serializers import (
    DoctorDetailSerializer,
    DoctorSerializer,
    HospitalSerializer,
    SpecialtySerializer,
)


class SpecialtyViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Specialty.objects.all()
    serializer_class = SpecialtySerializer
    pagination_class = None


class HospitalViewSet(viewsets.ReadOnlyModelViewSet):
    queryset = Hospital.objects.all()
    serializer_class = HospitalSerializer
    pagination_class = None


class DoctorViewSet(viewsets.ReadOnlyModelViewSet):
    filter_backends = [filters.SearchFilter, filters.OrderingFilter]
    search_fields = ['user__first_name', 'user__last_name']
    ordering_fields = ['rating', 'fee', 'experience_years']

    def get_queryset(self):
        qs = Doctor.objects.filter(is_active=True).select_related('user', 'hospital', 'specialty')
        params = self.request.query_params

        if params.get('specialty'):
            qs = qs.filter(specialty__name__iexact=params['specialty'])
        if params.get('city'):
            qs = qs.filter(hospital__city__iexact=params['city'])
        if params.get('hospital'):
            qs = qs.filter(hospital_id=params['hospital'])
        return qs

    def get_serializer_class(self):
        if self.action == 'retrieve':
            return DoctorDetailSerializer
        return DoctorSerializer

    @action(detail=True, methods=['get'])
    def slots(self, request, pk=None):
        doctor = self.get_object()

        try:
            day = datetime.strptime(request.query_params.get('date', ''), '%Y-%m-%d').date()
        except ValueError:
            return Response({'detail': 'Use ?date=YYYY-MM-DD'}, status=400)

        schedule = doctor.schedules.filter(weekday=day.weekday()).first()
        if schedule is None:
            return Response({'date': day, 'slots': []})

        taken = set(
            doctor.appointments.exclude(status='cancelled')
            .filter(date=day)
            .values_list('start_time', flat=True)
        )

        step = timedelta(minutes=schedule.slot_minutes)
        current = datetime.combine(day, schedule.start_time)
        end = datetime.combine(day, schedule.end_time)
        now = timezone.localtime().replace(tzinfo=None)

        slots = []
        while current + step <= end:
            slot_time = current.time()
            slots.append({
                'time': slot_time.strftime('%H:%M'),
                'available': slot_time not in taken and current > now,
            })
            current += step

        return Response({'date': day, 'slots': slots})