from concurrent.futures import ThreadPoolExecutor
from datetime import timedelta
from threading import Barrier
from types import SimpleNamespace
from unittest.mock import patch
from uuid import uuid4

from django.contrib.auth import get_user_model
from django.db import connection, connections, close_old_connections
from django.db.migrations.executor import MigrationExecutor
from django.test import TestCase, TransactionTestCase, override_settings
from django.utils import timezone
from rest_framework.exceptions import PermissionDenied
from rest_framework.test import APIClient

from .loyalty import confirm_visit, reject_visit, collect_reward
from .models import Location, Plan, Order, Membership, MemberProfile, Visit, Reward, RewardRedemption, LoyaltyEntry


def make_member(name='member', points=0, rate=10):
    user = get_user_model().objects.create_user(f'{name}@example.com', password='Strong-Pass-2026!')
    plan = Plan.objects.create(name='Karnet', price=149, days=30, points_per_visit=rate)
    order = Order.objects.create(user=user, plan=plan, plan_name=plan.name, amount=149, days=30, status='paid', points_per_visit=rate)
    now = timezone.now()
    membership = Membership.objects.create(user=user, order=order, starts_at=now - timedelta(days=1), ends_at=now + timedelta(days=29))
    MemberProfile.objects.create(user=user, points=points)
    return user, membership


def make_reception():
    return get_user_model().objects.create_superuser('reception@example.com', password='Strong-Staff-2026!')


class LoyaltyTests(TestCase):
    def setUp(self):
        self.user, self.membership = make_member()
        self.other, _ = make_member('other')
        self.staff = make_reception()
        self.location = Location.objects.create(name='Klub', address='Warszawa', hours='6–23')
        self.reward = Reward.objects.create(code='bidon', name='Bidon', cost=100, stock=2)
        self.client = APIClient(enforce_csrf_checks=True)

    def sign_in(self, user=None):
        self.client.force_login(user or self.user)
        self.client.get('/api/csrf/')
        return {'HTTP_X_CSRFTOKEN': self.client.cookies['csrftoken'].value}

    def request_visit(self, **extra):
        return self.client.post('/api/loyalty/visits/', {'location_id': self.location.pk, **extra}, format='json', **self.sign_in())

    def test_auth_csrf_and_client_cannot_award_points(self):
        self.assertEqual(self.client.get('/api/loyalty/').status_code, 403)
        headers = self.sign_in()
        self.assertEqual(self.client.post('/api/loyalty/visits/', {'location_id': self.location.pk}, format='json').status_code, 403)
        response = self.request_visit(points=99999, status='confirmed', day='2000-01-01', user_id=self.other.pk)
        self.assertEqual(response.status_code, 201)
        visit = Visit.objects.get()
        self.assertEqual(visit.status, 'pending')
        self.assertEqual(visit.points, 10)
        self.assertEqual(visit.day, timezone.localdate())
        self.assertEqual(visit.user, self.user)
        self.assertEqual(MemberProfile.objects.get(user=self.user).points, 0)
        self.assertFalse(LoyaltyEntry.objects.exists())
        with self.assertRaises(PermissionDenied): confirm_visit(visit.pk, self.user)

    def test_reception_confirms_once_and_tiers_use_purchase_snapshot(self):
        self.membership.order.points_per_visit = 20
        self.membership.order.save()
        self.membership.order.plan.points_per_visit = 1
        self.membership.order.plan.save()
        self.request_visit()
        visit = Visit.objects.get()
        self.assertEqual(visit.points, 20)
        self.assertTrue(confirm_visit(visit.pk, self.staff))
        self.assertFalse(confirm_visit(visit.pk, self.staff))
        profile = MemberProfile.objects.get(user=self.user)
        self.assertEqual((profile.points, profile.total_earned), (20, 20))
        self.assertEqual(LoyaltyEntry.objects.count(), 1)
        visit.refresh_from_db()
        self.assertEqual(visit.confirmed_by, self.staff)

    def test_one_request_per_day_across_clubs_and_rejection_awards_nothing(self):
        first = self.request_visit()
        other_club = Location.objects.create(name='Inny', address='Warszawa', hours='6–23')
        response = self.client.post('/api/loyalty/visits/', {'location_id': other_club.pk}, format='json', **self.sign_in())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.json()['id'], first.json()['id'])
        visit = Visit.objects.get()
        self.assertTrue(reject_visit(visit.pk, self.staff))
        self.assertFalse(confirm_visit(visit.pk, self.staff))
        self.assertEqual(MemberProfile.objects.get(user=self.user).points, 0)
        self.assertFalse(LoyaltyEntry.objects.exists())

    def test_no_visit_without_current_paid_membership_and_future_plan_does_not_raise_rate(self):
        premium = Plan.objects.create(name='Premium', price=389, days=90, points_per_visit=20)
        order = Order.objects.create(user=self.user, plan=premium, amount=389, days=90, plan_name='Premium', status='paid', points_per_visit=20)
        Membership.objects.create(user=self.user, order=order, starts_at=self.membership.ends_at, ends_at=self.membership.ends_at + timedelta(days=90))
        self.sign_in()
        self.assertEqual(self.client.get('/api/loyalty/').json()['points_per_visit'], 10)
        self.membership.order.status = 'pending'
        self.membership.order.save()
        self.assertEqual(self.request_visit().status_code, 403)
        self.assertFalse(Visit.objects.exists())
        self.membership.order.status = 'paid'
        self.membership.order.save()
        self.membership.ends_at = timezone.now() - timedelta(seconds=1)
        self.membership.save()
        self.assertEqual(self.request_visit().status_code, 403)

    def test_wallet_history_and_codes_are_private(self):
        self.request_visit()
        confirm_visit(Visit.objects.get().pk, self.staff)
        self.sign_in(self.other)
        data = self.client.get('/api/loyalty/').json()
        self.assertEqual(data['points'], 0)
        self.assertEqual(data['history'], [])
        self.assertEqual(data['visits'], [])
        self.assertEqual(data['redemptions'], [])
        self.assertIsNone(data['today_visit'])

    def test_reward_exchange_is_atomic_idempotent_and_uses_server_cost(self):
        MemberProfile.objects.filter(user=self.user).update(points=150, total_earned=150)
        headers = self.sign_in()
        request_id = str(uuid4())
        url = f'/api/loyalty/rewards/{self.reward.pk}/redeem/'
        self.assertEqual(self.client.post(url, {'request_id': request_id}, format='json').status_code, 403)
        payload = {'request_id': request_id, 'cost': 1, 'user': self.other.pk}
        response = self.client.post(url, payload, format='json', **headers)
        self.assertEqual(response.status_code, 201)
        self.reward.name = 'Nowa nazwa'; self.reward.cost = 200; self.reward.save()
        repeated = self.client.post(url, payload, format='json', **headers)
        self.assertEqual(repeated.status_code, 200)
        self.assertEqual(repeated.json()['id'], response.json()['id'])
        profile = MemberProfile.objects.get(user=self.user)
        self.assertEqual((profile.points, profile.total_earned), (50, 150))
        self.assertEqual(RewardRedemption.objects.count(), 1)
        self.assertEqual(LoyaltyEntry.objects.get().delta, -100)
        redemption = RewardRedemption.objects.get()
        self.assertEqual(redemption.reward_name, 'Bidon')
        self.assertTrue(collect_reward(redemption.pk, self.staff))
        self.assertFalse(collect_reward(redemption.pk, self.staff))
        redemption.refresh_from_db()
        self.assertEqual(redemption.status, 'collected')
        with self.assertRaises(PermissionDenied): collect_reward(redemption.pk, self.user)

    def test_unaffordable_sold_out_and_inactive_rewards_change_nothing(self):
        headers = self.sign_in()
        url = f'/api/loyalty/rewards/{self.reward.pk}/redeem/'
        def redeem(): return self.client.post(url, {'request_id': str(uuid4())}, format='json', **headers)
        self.assertEqual(redeem().status_code, 409)
        MemberProfile.objects.filter(user=self.user).update(points=100)
        self.reward.stock = 0; self.reward.save()
        self.assertEqual(redeem().status_code, 409)
        self.reward.stock = 2; self.reward.active = False; self.reward.save()
        self.assertEqual(redeem().status_code, 404)
        self.assertEqual(MemberProfile.objects.get(user=self.user).points, 100)
        self.assertFalse(RewardRedemption.objects.exists())

    @override_settings(STRIPE_SECRET_KEY='sk_test_example', STRIPE_WEBHOOK_SECRET='whsec_test')
    @patch('gym.views.stripe.StripeClient')
    def test_checkout_snapshots_loyalty_rate(self, stripe_client):
        stripe_client.return_value.v1.checkout.sessions.create.return_value = SimpleNamespace(id='cs_test_snapshot', url='https://checkout.stripe.com/test')
        self.sign_in()
        plan = self.membership.order.plan
        plan.points_per_visit = 20; plan.save()
        response = self.client.post('/api/checkout/', {'plan_id': plan.pk}, format='json', **self.sign_in())
        self.assertEqual(response.status_code, 200)
        self.assertEqual(Order.objects.get(stripe_session_id='cs_test_snapshot').points_per_visit, 20)

    def test_reception_can_confirm_through_admin_action(self):
        self.request_visit()
        visit = Visit.objects.get()
        headers = self.sign_in(self.staff)
        response = self.client.post('/admin/gym/visit/', {'action': 'confirm', '_selected_action': [visit.pk]}, format='multipart', **headers)
        self.assertEqual(response.status_code, 302)
        self.assertEqual(MemberProfile.objects.get(user=self.user).points, 10)


class LoyaltyConcurrencyTests(TransactionTestCase):
    def setUp(self):
        if connection.vendor != 'postgresql': self.skipTest('Wymaga PostgreSQL; uruchamiany w CI.')
        self.user, self.membership = make_member(points=100)
        self.location = Location.objects.create(name='Klub', address='Warszawa', hours='6–23')

    def concurrent(self, tasks, action):
        barrier = Barrier(2)
        def run(task):
            close_old_connections()
            try:
                barrier.wait(timeout=10)
                return action(task)
            finally: connections.close_all()
        with ThreadPoolExecutor(max_workers=2) as pool: return list(pool.map(run, tasks))

    def authenticated_client(self, user):
        client = APIClient()
        client.force_authenticate(get_user_model().objects.get(pk=user.pk))
        return client

    def test_double_visit_request_creates_one_pending_visit(self):
        outcomes = self.concurrent([1, 2], lambda _: self.authenticated_client(self.user).post('/api/loyalty/visits/', {'location_id': self.location.pk}, format='json').status_code)
        self.assertEqual(sorted(outcomes), [200, 201])
        self.assertEqual(Visit.objects.count(), 1)

    def test_double_confirmation_awards_once(self):
        visit = Visit.objects.create(user=self.user, membership=self.membership, location=self.location, day=timezone.localdate(), points=10)
        staff = make_reception()
        outcomes = self.concurrent([1, 2], lambda _: confirm_visit(visit.pk, get_user_model().objects.get(pk=staff.pk)))
        self.assertEqual(sorted(outcomes), [False, True])
        self.assertEqual(MemberProfile.objects.get(user=self.user).points, 110)
        self.assertEqual(LoyaltyEntry.objects.count(), 1)

    def test_double_spend_cannot_overdraw_balance(self):
        reward = Reward.objects.create(code='reward', name='Test', cost=80, stock=10)
        url = f'/api/loyalty/rewards/{reward.pk}/redeem/'
        outcomes = self.concurrent([uuid4(), uuid4()], lambda key: self.authenticated_client(self.user).post(url, {'request_id': str(key)}, format='json').status_code)
        self.assertEqual(sorted(outcomes), [201, 409])
        self.assertEqual(MemberProfile.objects.get(user=self.user).points, 20)
        self.assertEqual(RewardRedemption.objects.count(), 1)

    def test_last_reward_cannot_be_claimed_twice(self):
        other, _ = make_member('other', points=100)
        reward = Reward.objects.create(code='last', name='Ostatnia', cost=80, stock=1)
        url = f'/api/loyalty/rewards/{reward.pk}/redeem/'
        outcomes = self.concurrent([self.user, other], lambda user: self.authenticated_client(user).post(url, {'request_id': str(uuid4())}, format='json').status_code)
        self.assertEqual(sorted(outcomes), [201, 409])
        reward.refresh_from_db()
        self.assertEqual(reward.stock, 0)
        self.assertEqual(RewardRedemption.objects.count(), 1)

    def test_same_exchange_request_deducts_points_once(self):
        reward = Reward.objects.create(code='once', name='Test', cost=30, stock=10)
        key = str(uuid4())
        url = f'/api/loyalty/rewards/{reward.pk}/redeem/'
        outcomes = self.concurrent([1, 2], lambda _: self.authenticated_client(self.user).post(url, {'request_id': key}, format='json').status_code)
        self.assertEqual(sorted(outcomes), [200, 201])
        self.assertEqual(MemberProfile.objects.get(user=self.user).points, 70)
        self.assertEqual(RewardRedemption.objects.count(), 1)


class LoyaltyMigrationTests(TransactionTestCase):
    def test_existing_purchases_receive_rates_without_losing_bookings(self):
        executor = MigrationExecutor(connection)
        latest = executor.loader.graph.leaf_nodes()
        old_target = [('gym', '0002_gymclass_demo_key_consultationslot_consultation_and_more')]
        try:
            executor.migrate(old_target)
            old = executor.loader.project_state(old_target).apps
            user = old.get_model('auth', 'User').objects.create(username='legacy@example.com', password='!')
            order_ids = []
            for days, amount in [(1, 39), (30, 149), (90, 389)]:
                plan = old.get_model('gym', 'Plan').objects.create(name=f'{days} dni', days=days, price=amount)
                order = old.get_model('gym', 'Order').objects.create(user_id=user.pk, plan_id=plan.pk,
                    plan_name=plan.name, days=days, amount=amount, status='paid')
                order_ids.append(order.pk)
            location = old.get_model('gym', 'Location').objects.create(name='Klub')
            gym_class = old.get_model('gym', 'GymClass').objects.create(name='Zajęcia', location_id=location.pk, starts_at=timezone.now())
            booking = old.get_model('gym', 'Booking').objects.create(user_id=user.pk, gym_class_id=gym_class.pk)
            executor = MigrationExecutor(connection)
            executor.migrate(latest)
            new = executor.loader.project_state(latest).apps
            orders = new.get_model('gym', 'Order')
            self.assertEqual([orders.objects.get(pk=pk).points_per_visit for pk in order_ids], [5, 10, 20])
            self.assertEqual(orders.objects.get(pk=order_ids[2]).status, 'paid')
            self.assertEqual(new.get_model('gym', 'Booking').objects.get(pk=booking.pk).user_id, user.pk)
        finally:
            MigrationExecutor(connection).migrate(latest)


