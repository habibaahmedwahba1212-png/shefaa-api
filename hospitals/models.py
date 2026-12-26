from django.conf import settings
from django.db import models
from django.db.models import F, Q


class Hospital(models.Model):
    name = models.CharField(max_length=200)
    city = models.CharField(max_length=100)
    address = models.CharField(max_length=255, blank=True)
    phone = models.CharField(max_length=20, blank=True)

    class Meta:
        ordering = ['name']

    def __str__(self):
        return f'{self.name} ({self.city})'


class Specialty(models.Model):
    name = models.CharField(max_length=100, unique=True)
    description = models.CharField(max_length=255, blank=True)

    class Meta:
        ordering = ['name']
        verbose_name_plural = 'specialties'

    def __str__(self):
        return self.name


class Doctor(models.Model):
    user = models.OneToOneField(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='doctor_profile',
        limit_choices_to={'role': 'doctor'},
    )
    hospital = models.ForeignKey(Hospital, on_delete=models.PROTECT, related_name='doctors')
    specialty = models.ForeignKey(Specialty, on_delete=models.PROTECT, related_name='doctors')
    experience_years = models.PositiveSmallIntegerField(default=0)
    fee = models.DecimalField(max_digits=8, decimal_places=2)
    bio = models.TextField(blank=True)
    # مؤقتاً: هنحسبهم من التقييمات الحقيقية لما نعمل نظام التقييمات
    rating = models.DecimalField(max_digits=2, decimal_places=1, default=0)
    reviews_count = models.PositiveIntegerField(default=0)
    is_active = models.BooleanField(default=True)

    class Meta:
        ordering = ['user__first_name', 'user__last_name']

    @property
    def full_name(self):
        return self.user.get_full_name() or self.user.username

    def __str__(self):
        return f'Dr. {self.full_name}'


class WorkingSchedule(models.Model):
    class Weekday(models.IntegerChoices):
        MONDAY = 0, 'Monday'
        TUESDAY = 1, 'Tuesday'
        WEDNESDAY = 2, 'Wednesday'
        THURSDAY = 3, 'Thursday'
        FRIDAY = 4, 'Friday'
        SATURDAY = 5, 'Saturday'
        SUNDAY = 6, 'Sunday'

    doctor = models.ForeignKey(Doctor, on_delete=models.CASCADE, related_name='schedules')
    weekday = models.PositiveSmallIntegerField(choices=Weekday.choices)
    start_time = models.TimeField()
    end_time = models.TimeField()
    slot_minutes = models.PositiveSmallIntegerField(default=30)

    class Meta:
        ordering = ['doctor', 'weekday']
        constraints = [
            models.UniqueConstraint(fields=['doctor', 'weekday'], name='unique_doctor_weekday'),
            models.CheckConstraint(
                condition=Q(end_time__gt=F('start_time')),
                name='schedule_end_after_start',
            ),
        ]

    def __str__(self):
        return f'{self.doctor} - {self.get_weekday_display()} {self.start_time:%H:%M}-{self.end_time:%H:%M}'