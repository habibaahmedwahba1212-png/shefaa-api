from datetime import datetime, timedelta

from django.conf import settings
from django.core.exceptions import ValidationError
from django.db import models
from django.db.models import Q
from django.utils import timezone


class Appointment(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Pending'
        CONFIRMED = 'confirmed', 'Confirmed'
        COMPLETED = 'completed', 'Completed'
        CANCELLED = 'cancelled', 'Cancelled'
        NO_SHOW = 'no_show', 'No show'

    patient = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.CASCADE,
        related_name='appointments',
        limit_choices_to={'role': 'patient'},
    )
    doctor = models.ForeignKey(
        'hospitals.Doctor',
        on_delete=models.PROTECT,
        related_name='appointments',
    )
    date = models.DateField()
    start_time = models.TimeField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    notes = models.TextField(blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ['date', 'start_time']
        constraints = [
            # نفس الدكتور + نفس اليوم + نفس الوقت: ممنوع، إلا لو الموعد القديم ملغي
            models.UniqueConstraint(
                fields=['doctor', 'date', 'start_time'],
                condition=~Q(status='cancelled'),
                name='unique_active_doctor_slot',
            ),
        ]

    def clean(self):
        super().clean()
        # نفحص القواعد دي عند إنشاء موعد جديد بس
        if not self._state.adding:
            return
        if not (self.doctor_id and self.date and self.start_time):
            return

        if not self.doctor.is_active:
            raise ValidationError('This doctor is not accepting appointments.')

        start = datetime.combine(self.date, self.start_time)
        if start <= timezone.localtime().replace(tzinfo=None):
            raise ValidationError('You cannot book an appointment in the past.')

        schedule = self.doctor.schedules.filter(weekday=self.date.weekday()).first()
        if schedule is None:
            raise ValidationError('The doctor does not work on this day.')

        opens = datetime.combine(self.date, schedule.start_time)
        closes = datetime.combine(self.date, schedule.end_time)
        slot = timedelta(minutes=schedule.slot_minutes)

        if start < opens or start + slot > closes or (start - opens) % slot != timedelta(0):
            raise ValidationError(
                f'This time is not an available slot. Slots are {schedule.slot_minutes} minutes '
                f'between {schedule.start_time:%H:%M} and {schedule.end_time:%H:%M}.'
            )

    def __str__(self):
        return f'{self.patient} -> {self.doctor} on {self.date} {self.start_time:%H:%M}'