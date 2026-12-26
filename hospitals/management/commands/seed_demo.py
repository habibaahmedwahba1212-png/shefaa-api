import random
from datetime import date, datetime, time, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.hashers import make_password
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from appointments.models import Appointment
from hospitals.models import Doctor, Hospital, Specialty, WorkingSchedule

User = get_user_model()

FEMALE = ['Salma', 'Nour', 'Mona', 'Laila', 'Dina', 'Reem', 'Hana', 'Yasmin', 'Mariam', 'Fatma',
          'Aya', 'Rana', 'Heba', 'Nada', 'Sara', 'Farida', 'Jana', 'Malak', 'Nermeen', 'Dalia']
MALE = ['Omar', 'Youssef', 'Karim', 'Ahmed', 'Mohamed', 'Mahmoud', 'Mostafa', 'Tarek', 'Hany', 'Khaled',
        'Amr', 'Ali', 'Hassan', 'Ibrahim', 'Sherif', 'Walid', 'Ramy', 'Adel', 'Samir', 'Hossam']
LAST = ['Hassan', 'Samir', 'Nabil', 'Adel', 'Fathy', 'Ibrahim', 'Mostafa', 'Farouk', 'Mansour', 'Aly',
        'Sherif', 'Zaki', 'Said', 'Ramadan', 'Gamal', 'Salem', 'Khalil', 'Hegazy', 'Shaker', 'Ghoneim',
        'Soliman', 'Eid', 'Metwally', 'Barakat', 'Abdelrahman']

HOSPITALS = [
    ('Nile Care Hospital', 'Cairo', '12 Corniche St'),
    ('Pyramids General Hospital', 'Giza', '45 Haram St'),
    ('Mediterranean Medical Center', 'Alexandria', '8 Port Said St'),
    ('Delta Specialty Hospital', 'Mansoura', '3 University St'),
    ('Garden City Clinic', 'Tanta', '27 Station Sq'),
]

SPECIALTIES = [
    ('Cardiology', 'Heart and blood vessels'),
    ('Neurology', 'Brain and nervous system'),
    ('Orthopedics', 'Bones, joints and muscles'),
    ('Dermatology', 'Skin, hair and nails'),
    ('Ophthalmology', 'Eye care and vision'),
    ('Pediatrics', 'Health care for children'),
    ('Dentistry', 'Teeth and oral health'),
    ('General Practice', 'Everyday health concerns'),
    ('Gynecology', "Women's health"),
    ('ENT', 'Ear, nose and throat'),
    ('Urology', 'Urinary system'),
    ('Psychiatry', 'Mental health'),
]


def slot_times(start, end, minutes):
    cur = datetime.combine(date.today(), start)
    stop = datetime.combine(date.today(), end)
    step = timedelta(minutes=minutes)
    out = []
    while cur + step <= stop:
        out.append(cur.time())
        cur += step
    return out


class Command(BaseCommand):
    help = 'Fill the database with fake demo data (doctors, patients, appointments).'

    def add_arguments(self, parser):
        parser.add_argument('--doctors', type=int, default=60)
        parser.add_argument('--patients', type=int, default=150)
        parser.add_argument('--appointments', type=int, default=1000)
        parser.add_argument('--seed', type=int, default=2026)

    @transaction.atomic
    def handle(self, *args, **opts):
        rng = random.Random(opts['seed'])
        password = make_password('Demo@12345')

        self.clear_old_demo_data()
        hospitals = self.create_hospitals()
        specialties = self.create_specialties()
        doctors, doctor_slots = self.create_doctors(rng, password, opts['doctors'], hospitals, specialties)
        patients = self.create_patients(rng, password, opts['patients'])
        created = self.create_appointments(rng, doctors, doctor_slots, patients, opts['appointments'])

        self.stdout.write(self.style.SUCCESS(
            f'Done: {len(doctors)} doctors, {len(patients)} patients, {created} appointments.'
        ))
        self.stdout.write('Demo logins (password Demo@12345): patient@example.com, doctor@example.com')

    def clear_old_demo_data(self):
        demo_users = User.objects.filter(username__startswith='demo_')
        Appointment.objects.filter(Q(patient__in=demo_users) | Q(doctor__user__in=demo_users)).delete()
        demo_users.delete()

    def create_hospitals(self):
        result = []
        for name, city, address in HOSPITALS:
            hospital, _ = Hospital.objects.get_or_create(
                name=name, defaults={'city': city, 'address': address, 'phone': '19000'}
            )
            result.append(hospital)
        return result

    def create_specialties(self):
        return [
            Specialty.objects.get_or_create(name=name, defaults={'description': desc})[0]
            for name, desc in SPECIALTIES
        ]

    def phone(self, rng):
        return '01' + rng.choice('0125') + ''.join(rng.choice('0123456789') for _ in range(8))

    def create_doctors(self, rng, password, count, hospitals, specialties):
        used = set()
        doctors = []
        doctor_slots = {}

        for i in range(count):
            while True:
                female = rng.random() < 0.45
                first = rng.choice(FEMALE if female else MALE)
                last = rng.choice(LAST)
                if (first, last) not in used:
                    used.add((first, last))
                    break

            user = User.objects.create(
                username='demo_doctor' if i == 0 else f'demo_doc_{i}',
                email='doctor@example.com' if i == 0 else f'demo.doctor{i}@example.com',
                first_name=first,
                last_name=last,
                role='doctor',
                password=password,
                phone=self.phone(rng),
            )

            hospital = rng.choice(hospitals)
            specialty = rng.choice(specialties)
            experience = rng.randint(3, 30)
            fee = Decimal(50 * round((150 + experience * 12 + rng.randint(0, 250)) / 50))
            rating = Decimal(str(round(rng.uniform(3.8, 5.0), 1)))

            doctor = Doctor.objects.create(
                user=user,
                hospital=hospital,
                specialty=specialty,
                experience_years=experience,
                fee=fee,
                rating=rating,
                reviews_count=rng.randint(5, 400),
                bio=f'{specialty.name} specialist with {experience} years of experience at {hospital.name}.',
            )

            start_hour = rng.choice([9, 10, 12, 16])
            hours = rng.randint(4, 6)
            slot_minutes = rng.choice([20, 30, 30, 45])
            start, end = time(start_hour), time(start_hour + hours)
            weekdays = rng.sample([5, 6, 0, 1, 2, 3], k=rng.randint(3, 5))

            WorkingSchedule.objects.bulk_create([
                WorkingSchedule(doctor=doctor, weekday=w, start_time=start, end_time=end, slot_minutes=slot_minutes)
                for w in weekdays
            ])
            times = slot_times(start, end, slot_minutes)
            doctor_slots[doctor.id] = {w: times for w in weekdays}
            doctors.append(doctor)

        return doctors, doctor_slots

    def create_patients(self, rng, password, count):
        patients = []
        for i in range(count):
            female = rng.random() < 0.5
            patients.append(User.objects.create(
                username='demo_patient' if i == 0 else f'demo_pat_{i}',
                email='patient@example.com' if i == 0 else f'demo.patient{i}@example.com',
                first_name=rng.choice(FEMALE if female else MALE),
                last_name=rng.choice(LAST),
                role='patient',
                password=password,
                phone=self.phone(rng),
            ))
        return patients

    def create_appointments(self, rng, doctors, doctor_slots, patients, target):
        today = timezone.localdate()
        taken = set(Appointment.objects.values_list('doctor_id', 'date', 'start_time'))
        planned = []
        attempts = 0

        while len(planned) < target and attempts < target * 30:
            attempts += 1
            doctor = rng.choice(doctors)
            day = today + timedelta(days=rng.randint(-45, 21))
            if day == today:
                continue
            times = doctor_slots[doctor.id].get(day.weekday())
            if not times:
                continue
            slot = rng.choice(times)
            key = (doctor.id, day, slot)
            if key in taken:
                continue
            taken.add(key)

            roll = rng.random()
            if day < today:
                status = 'completed' if roll < 0.72 else 'cancelled' if roll < 0.84 else 'no_show'
            else:
                status = 'confirmed' if roll < 0.55 else 'pending' if roll < 0.9 else 'cancelled'

            planned.append(Appointment(
                patient=rng.choice(patients), doctor=doctor, date=day, start_time=slot, status=status,
            ))

        Appointment.objects.bulk_create(planned, batch_size=500)
        return len(planned)