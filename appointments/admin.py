from django.contrib import admin

from .models import Appointment


@admin.register(Appointment)
class AppointmentAdmin(admin.ModelAdmin):
    list_display = ('date', 'start_time', 'doctor', 'patient', 'status')
    list_filter = ('status', 'date', 'doctor__specialty')
    search_fields = ('patient__username', 'patient__first_name', 'doctor__user__first_name')
    date_hierarchy = 'date'