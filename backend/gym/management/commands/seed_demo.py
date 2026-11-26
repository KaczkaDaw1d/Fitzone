from datetime import datetime, timedelta, time
from django.core.management.base import BaseCommand
from django.utils import timezone
from django.db import transaction
from gym.models import Location, Plan, GymClass, Trainer, ConsultationSlot, Reward
from gym.demo_data import TRAINERS, WEEK
from gym.class_descriptions import DESCRIPTIONS

class Command(BaseCommand):
    help = 'Dodaje przykładową ofertę i grafik na 14 dni. Nie tworzy kont ani płatności.'
    def handle(self, *args, **kwargs):
        center, _ = Location.objects.get_or_create(name='Warszawa · Centrum', defaults={
            'address': 'ul. Marszałkowska 104, Warszawa', 'hours': 'Codziennie · 06:00–23:00',
            'maps_url': 'https://www.google.com/maps/search/?api=1&query=Marszalkowska+104+Warszawa'})
        mokotow, _ = Location.objects.get_or_create(name='Warszawa · Mokotów', defaults={
            'address': 'ul. Puławska 39, Warszawa', 'hours': 'Codziennie · 06:00–23:00',
            'maps_url': 'https://www.google.com/maps/search/?api=1&query=Pulawska+39+Warszawa'})
        for name, price, days, description, featured in [
            ('Na próbę', '39.00', 1, 'Jeden dzień. Pełna energia. Poznaj swój nowy klub.', False),
            ('Twój rytm', '149.00', 30, '30 dni treningów i zajęć grupowych bez limitu.', True),
            ('Pełna moc', '389.00', 90, '90 dni regularności. Zbuduj nawyk, który zostaje.', False),
        ]:
            Plan.objects.get_or_create(name=name, defaults={'price': price, 'days': days, 'description': description, 'featured': featured, 'points_per_visit': 5 if days == 1 else 20 if days >= 90 else 10})
        for code, name, cost, stock, description in [
            ('napoj', 'Napój izotoniczny', 100, 100, 'Jedna butelka napoju izotonicznego 500 ml. Odbiór w recepcji.'),
            ('bidon', 'Bidon FitZone', 200, 50, 'Bidon treningowy 700 ml na kolejne aktywne dni. Odbiór w recepcji.'),
            ('recznik', 'Ręcznik treningowy', 400, 25, 'Poręczny ręcznik z kolekcji FitZone. Odbiór w recepcji.'),
            ('trening', 'Trening personalny 30 min', 700, 10, 'Indywidualna sesja z trenerem. Termin ustal w recepcji po wymianie punktów.'),
        ]:
            Reward.objects.get_or_create(code=code, defaults={'name': name, 'cost': cost, 'stock': stock, 'description': description})
        clubs = [center, mokotow]
        for name, description in DESCRIPTIONS.items():
            GymClass.objects.filter(name=name, description='').update(description=description)
        trainers = []
        for profile in TRAINERS:
            data = profile.copy()
            club, photo_id = data.pop('club'), data.pop('photo_id')
            data['location'] = clubs[club]
            data['photo_url'] = f'https://images.pexels.com/photos/{photo_id}/pexels-photo-{photo_id}.jpeg?auto=compress&cs=tinysrgb&w=800'
            trainer, _ = Trainer.objects.get_or_create(slug=data.pop('slug'), defaults=data)
            trainers.append(trainer)
        legacy = [('Morning Flow', 7, 30, 0, 'Anna Nowak'), ('Strong Body', 17, 0, 1, 'Michał Wójcik'),
                  ('HIIT the Beat', 18, 30, 0, 'Julia Kowalska'), ('Evening Reset', 20, 0, 1, 'Anna Nowak')]
        for offset in range(14):
            day = timezone.localdate() + timedelta(days=offset)
            for index, (name, category, coach, hour, minute, duration, club) in enumerate(WEEK[day.weekday()]):
                start = timezone.make_aware(datetime.combine(day, time(hour, minute)))
                key = f'weekly-v2:{day}:{index}'
                if GymClass.objects.filter(demo_key=key).exists(): continue
                values = dict(name=name, description=DESCRIPTIONS[name], category=category, trainer=TRAINERS[coach]['name'],
                              starts_at=start, duration=duration, location=clubs[club], capacity=16)
                # Upgrade only the exact, unreserved legacy demo row. Bookings and custom classes stay intact.
                old_name, old_hour, old_minute, old_club, old_trainer = legacy[index]
                with transaction.atomic():
                    old = GymClass.objects.select_for_update().filter(demo_key__isnull=True, name=old_name,
                        trainer=old_trainer, location=clubs[old_club],
                        starts_at=timezone.make_aware(datetime.combine(day, time(old_hour, old_minute)))).first()
                    if old and not old.bookings.exists() and old.starts_at > timezone.now():
                        for field, value in values.items(): setattr(old, field, value)
                        old.demo_key = key
                        old.save()
                    else:
                        GymClass.objects.get_or_create(demo_key=key, defaults=values)
            if day.weekday() < 5:
                for coach in trainers:
                    for hour in [12, 14]:
                        start = timezone.make_aware(datetime.combine(day, time(hour)))
                        if start > timezone.now():
                            ConsultationSlot.objects.get_or_create(trainer=coach, starts_at=start,
                                defaults={'location': coach.location, 'duration': 30})
        self.stdout.write(self.style.SUCCESS('Oferta i przykładowy grafik gotowe. Lokalizacje są fikcyjnymi klubami projektu.'))

