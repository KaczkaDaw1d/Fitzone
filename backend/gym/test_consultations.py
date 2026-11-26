from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, time, timedelta
from io import StringIO
from threading import Barrier

from django.contrib.auth import get_user_model
from django.core.management import call_command
from django.db import connection, connections, close_old_connections
from django.test import TestCase, TransactionTestCase
from django.utils import timezone
from rest_framework.test import APIClient

from .models import Booking, Consultation, ConsultationSlot, GymClass, Location, Trainer


def setup_data():
    user = get_user_model().objects.create_user('one@example.com', password='Strong-Pass-2026!')
    other = get_user_model().objects.create_user('two@example.com', password='Strong-Pass-2026!')
    location = Location.objects.create(name='Klub', address='Warszawa', hours='6–23', maps_url='https://example.com')
    trainer = Trainer.objects.create(slug='test', name='Trener', location=location,
        specialty='Siła', bio='Fikcyjny opis', qualifications=['Trener personalny'])
    slot = ConsultationSlot.objects.create(trainer=trainer, location=location, starts_at=timezone.now() + timedelta(days=2))
    return user, other, location, trainer, slot


class ConsultationTests(TestCase):
    def setUp(self):
        self.user, self.other, self.location, self.trainer, self.slot = setup_data()
        self.client = APIClient(enforce_csrf_checks=True)
        self.url = f'/api/consultation-slots/{self.slot.pk}/reserve/'

    def sign_in(self, user=None):
        self.client.force_login(user or self.user)
        self.client.get('/api/csrf/')
        return {'HTTP_X_CSRFTOKEN': self.client.cookies['csrftoken'].value}

    def test_public_profiles_slots_and_no_private_details(self):
        Consultation.objects.create(user=self.other, slot=self.slot)
        result = self.client.get('/api/trainers/').json()
        self.assertEqual(result['trainers'][0]['name'], 'Trener')
        self.assertFalse(result['slots'][0]['available'])
        self.assertFalse(result['slots'][0]['booked'])
        self.assertNotIn('user', result['slots'][0])
        self.assertNotIn('two@example.com', str(result))

    def test_auth_csrf_reservation_and_double_booking(self):
        self.assertEqual(self.client.post(self.url).status_code, 403)
        headers = self.sign_in()
        self.assertEqual(self.client.post(self.url).status_code, 403)
        self.assertEqual(self.client.post(self.url, **headers).status_code, 201)
        # No paid membership is needed for a free introductory consultation.
        self.assertEqual(self.client.get('/api/me/').json()['consultations'][0]['trainer_name'], 'Trener')
        self.assertTrue(self.client.get('/api/trainers/').json()['slots'][0]['booked'])
        self.assertEqual(self.client.post(self.url, **headers).status_code, 409)
        headers = self.sign_in(self.other)
        self.assertEqual(self.client.post(self.url, **headers).status_code, 409)
        self.assertEqual(self.client.get('/api/me/').json()['consultations'], [])

    def test_only_owner_can_cancel_and_slot_becomes_available(self):
        booking = Consultation.objects.create(user=self.user, slot=self.slot)
        url = f'/api/consultations/{booking.pk}/'
        headers = self.sign_in(self.other)
        self.assertEqual(self.client.delete(url, **headers).status_code, 404)
        headers = self.sign_in()
        self.assertEqual(self.client.delete(url).status_code, 403)
        self.assertEqual(self.client.delete(url, **headers).status_code, 204)
        self.assertTrue(self.client.get('/api/trainers/').json()['slots'][0]['available'])
        self.assertEqual(self.client.post(self.url, **headers).status_code, 201)

    def test_overlapping_consultation_rejected_but_adjacent_allowed(self):
        Consultation.objects.create(user=self.user, slot=self.slot)
        trainer = Trainer.objects.create(slug='other', name='Drugi', location=self.location)
        other_slot = ConsultationSlot.objects.create(trainer=trainer, location=self.location,
            starts_at=self.slot.starts_at + timedelta(minutes=15))
        headers = self.sign_in()
        url = f'/api/consultation-slots/{other_slot.pk}/reserve/'
        self.assertEqual(self.client.post(url, **headers).status_code, 409)
        other_slot.starts_at = self.slot.starts_at + timedelta(minutes=30)
        other_slot.save()
        self.assertEqual(self.client.post(url, **headers).status_code, 201)

    def test_expired_and_inactive_slots_rejected(self):
        headers = self.sign_in()
        self.slot.starts_at = timezone.now() - timedelta(hours=1)
        self.slot.save()
        self.assertEqual(self.client.post(self.url, **headers).status_code, 400)
        booking = Consultation.objects.create(user=self.user, slot=self.slot)
        self.assertEqual(self.client.delete(f'/api/consultations/{booking.pk}/', **headers).status_code, 400)
        self.assertEqual(self.client.get('/api/trainers/').json()['slots'], [])
        self.slot.starts_at = timezone.now() + timedelta(days=1)
        self.slot.active = False
        self.slot.save()
        self.assertEqual(self.client.post(self.url, **headers).status_code, 404)
        self.slot.active = True
        self.slot.save()
        self.trainer.active = False
        self.trainer.save()
        self.assertEqual(self.client.post(self.url, **headers).status_code, 404)


class ConsultationConcurrencyTests(TransactionTestCase):
    def test_one_slot_cannot_be_reserved_by_two_people(self):
        if connection.vendor != 'postgresql': self.skipTest('Wymaga PostgreSQL; uruchamiany w CI.')
        user, other, _, _, slot = setup_data()
        barrier = Barrier(2)
        def reserve(user_id):
            close_old_connections()
            try:
                client = APIClient()
                client.force_authenticate(get_user_model().objects.get(pk=user_id))
                barrier.wait(timeout=10)
                return client.post(f'/api/consultation-slots/{slot.pk}/reserve/').status_code
            finally: connections.close_all()
        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(reserve, [user.pk, other.pk]))
        self.assertEqual(sorted(results), [201, 409])
        self.assertEqual(Consultation.objects.count(), 1)


class VariedScheduleTests(TestCase):
    def test_different_weekdays_and_repeatable_seed(self):
        call_command('seed_demo', stdout=StringIO())
        days = {}
        for item in GymClass.objects.filter(demo_key__isnull=False):
            days.setdefault(timezone.localtime(item.starts_at).date(), []).append(item.name)
        signatures = {tuple(sorted(names)) for names in days.values()}
        self.assertEqual(len(signatures), 7)
        self.assertEqual(GymClass.objects.count(), 56)
        count = ConsultationSlot.objects.count()
        call_command('seed_demo', stdout=StringIO())
        self.assertEqual(GymClass.objects.count(), 56)
        self.assertEqual(Trainer.objects.count(), 4)
        self.assertEqual(ConsultationSlot.objects.count(), count)

    def test_legacy_bookings_and_custom_classes_survive_upgrade(self):
        user, _, _, _, _ = setup_data()
        day = timezone.localdate() + timedelta(days=1)
        club = Location.objects.create(name='Warszawa · Centrum', address='Test', hours='6–23')
        reserved = GymClass.objects.create(name='Morning Flow', trainer='Anna Nowak', category='Joga',
            location=club, starts_at=timezone.make_aware(datetime.combine(day, time(7, 30))))
        unreserved = GymClass.objects.create(name='HIIT the Beat', trainer='Julia Kowalska', category='Cardio',
            location=club, starts_at=timezone.make_aware(datetime.combine(day, time(18, 30))))
        custom = GymClass.objects.create(name='Moje zajęcia', trainer='Trener', category='Siła',
            location=club, starts_at=reserved.starts_at + timedelta(hours=1))
        booking = Booking.objects.create(user=user, gym_class=reserved)
        call_command('seed_demo', stdout=StringIO())
        reserved.refresh_from_db(); unreserved.refresh_from_db(); custom.refresh_from_db()
        self.assertEqual(reserved.name, 'Morning Flow')
        self.assertEqual(booking.gym_class_id, reserved.pk)
        self.assertTrue(Booking.objects.filter(pk=booking.pk).exists())
        self.assertIsNotNone(unreserved.demo_key)
        self.assertEqual(custom.name, 'Moje zajęcia')

