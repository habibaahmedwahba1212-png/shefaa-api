from django.contrib import admin

from .models import Doctor, Hospital, Specialty, WorkingSchedule


class WorkingScheduleInline(admin.TabularInline):
    model = WorkingSchedule
    extra = 1


@admin.register(Hospital)
class HospitalAdmin(admin.ModelAdmin):
    list_display = ('name', 'city', 'phone')
    list_filter = ('city',)
    search_fields = ('name', 'city')


@admin.register(Specialty)
class SpecialtyAdmin(admin.ModelAdmin):
    list_display = ('name', 'description')
    search_fields = ('name',)


@admin.register(Doctor)
class DoctorAdmin(admin.ModelAdmin):
    list_display = ('__str__', 'specialty', 'hospital', 'fee', 'rating', 'is_active')
    list_filter = ('specialty', 'hospital', 'is_active')
    search_fields = ('user__first_name', 'user__last_name', 'user__username')
    inlines = [WorkingScheduleInline]