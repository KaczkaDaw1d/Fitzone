from datetime import timedelta
from io import StringIO

from django.core.management import call_command
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from .class_descriptions import DESCRIPTIONS
from .demo_data import WEEK
from .models import GymClass, Location


class ClassDescriptionTests(TestCase):
    def test_all_weekly_classes_have_descriptions_and_catalog_returns_them(self):
        self.assertTrue(all(row[0] in DESCRIPTIONS for day in WEEK for row in day))
        call_command('seed_demo', stdout=StringIO())
        response = APIClient().get('/api/catalog/')
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['classes'])
        for item in response.json()['classes']:
            self.assertEqual(item['description'], DESCRIPTIONS[item['name']])

    def test_seed_preserves_custom_description_and_backfills_legacy_rows(self):
        location = Location.objects.create(name='Klub', address='Warszawa', hours='6–23')
        start = timezone.now() + timedelta(days=1)
        custom = GymClass.objects.create(name='Morning Flow', location=location, starts_at=start, description='Opis wpisany przez administratora.')
        legacy = GymClass.objects.create(name='Evening Reset', location=location, starts_at=start)
        call_command('seed_demo', stdout=StringIO())
        custom.refresh_from_db(); legacy.refresh_from_db()
        self.assertEqual(custom.description, 'Opis wpisany przez administratora.')
        self.assertEqual(legacy.description, DESCRIPTIONS['Evening Reset'])

