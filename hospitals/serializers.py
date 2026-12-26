from rest_framework import serializers

from .models import Doctor, Hospital, Specialty, WorkingSchedule


class SpecialtySerializer(serializers.ModelSerializer):
    class Meta:
        model = Specialty
        fields = ['id', 'name', 'description']


class HospitalSerializer(serializers.ModelSerializer):
    class Meta:
        model = Hospital
        fields = ['id', 'name', 'city', 'address', 'phone']


class WorkingScheduleSerializer(serializers.ModelSerializer):
    weekday_display = serializers.CharField(source='get_weekday_display', read_only=True)

    class Meta:
        model = WorkingSchedule
        fields = ['weekday', 'weekday_display', 'start_time', 'end_time', 'slot_minutes']


class DoctorSerializer(serializers.ModelSerializer):
    name = serializers.SerializerMethodField()
    specialty = serializers.CharField(source='specialty.name', read_only=True)
    hospital = serializers.CharField(source='hospital.name', read_only=True)
    city = serializers.CharField(source='hospital.city', read_only=True)

    class Meta:
        model = Doctor
        fields = [
            'id', 'name', 'specialty', 'hospital', 'city',
            'experience_years', 'fee', 'rating', 'reviews_count',
        ]

    def get_name(self, obj):
        return str(obj)


class DoctorDetailSerializer(DoctorSerializer):
    schedules = WorkingScheduleSerializer(many=True, read_only=True)

    class Meta(DoctorSerializer.Meta):
        fields = DoctorSerializer.Meta.fields + ['bio', 'schedules']