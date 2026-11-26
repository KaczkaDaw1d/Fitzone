"""Point awards, reward exchange and reception actions share a per-user lock."""
from django.contrib.auth import get_user_model
from django.db import transaction
from django.utils import timezone
from rest_framework import serializers
from rest_framework.exceptions import PermissionDenied, ValidationError, NotFound
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import MemberProfile, Membership, Visit, Reward, RewardRedemption, LoyaltyEntry, Location


def lock_member(user_id):
    get_user_model().objects.select_for_update().get(pk=user_id)
    profile, _ = MemberProfile.objects.get_or_create(user_id=user_id)
    return profile


def active_membership(user, now=None):
    now = now or timezone.now()
    return Membership.objects.filter(user=user, starts_at__lte=now, ends_at__gt=now,
        order__status='paid').select_related('order').order_by('-order__points_per_visit', '-ends_at').first()


def check_reception(actor, model):
    if not actor.is_active or not actor.is_staff or not actor.has_perm(f'gym.change_{model}'):
        raise PermissionDenied('Tę czynność może wykonać uprawniony pracownik recepcji.')


@transaction.atomic
def confirm_visit(visit_id, actor):
    check_reception(actor, 'visit')
    user_id = Visit.objects.values_list('user_id', flat=True).get(pk=visit_id)
    profile = lock_member(user_id)
    visit = Visit.objects.select_for_update().select_related('membership__order', 'location').get(pk=visit_id)
    if visit.status != Visit.Status.PENDING: return False
    membership = visit.membership
    if (membership.user_id != user_id or membership.order.status != 'paid'
        or not membership.starts_at <= visit.created_at < membership.ends_at):
        raise ValidationError('Karnet nie był ważny w chwili zgłoszenia wejścia.')
    LoyaltyEntry.objects.create(user_id=user_id, delta=visit.points, visit=visit,
        description=f'Wejście: {visit.location.name} · {visit.day}')
    profile.points += visit.points
    profile.total_earned += visit.points
    profile.save(update_fields=['points', 'total_earned'])
    visit.status = Visit.Status.CONFIRMED
    visit.confirmed_at = timezone.now()
    visit.confirmed_by = actor
    visit.save(update_fields=['status', 'confirmed_at', 'confirmed_by'])
    return True


@transaction.atomic
def reject_visit(visit_id, actor):
    check_reception(actor, 'visit')
    user_id = Visit.objects.values_list('user_id', flat=True).get(pk=visit_id)
    lock_member(user_id)
    visit = Visit.objects.select_for_update().get(pk=visit_id)
    if visit.status != Visit.Status.PENDING: return False
    visit.status = Visit.Status.REJECTED
    visit.confirmed_by = actor
    visit.confirmed_at = timezone.now()
    visit.save(update_fields=['status', 'confirmed_by', 'confirmed_at'])
    return True


@transaction.atomic
def collect_reward(redemption_id, actor):
    check_reception(actor, 'rewardredemption')
    redemption = RewardRedemption.objects.select_for_update().get(pk=redemption_id)
    if redemption.status != RewardRedemption.Status.READY: return False
    redemption.status = RewardRedemption.Status.COLLECTED
    redemption.collected_by = actor
    redemption.collected_at = timezone.now()
    redemption.save(update_fields=['status', 'collected_by', 'collected_at'])
    return True


class VisitSerializer(serializers.ModelSerializer):
    location_name = serializers.CharField(source='location.name')
    plan_name = serializers.CharField(source='membership.order.plan_name')
    class Meta:
        model = Visit
        fields = ['id', 'day', 'location_name', 'plan_name', 'points', 'status', 'created_at']


class RewardSerializer(serializers.ModelSerializer):
    class Meta:
        model = Reward
        fields = ['id', 'name', 'description', 'cost', 'stock']


class RedemptionSerializer(serializers.ModelSerializer):
    class Meta:
        model = RewardRedemption
        fields = ['id', 'reward_name', 'cost', 'status', 'created_at', 'collected_at']


class EntrySerializer(serializers.ModelSerializer):
    class Meta:
        model = LoyaltyEntry
        fields = ['id', 'delta', 'description', 'created_at']


class LoyaltyView(APIView):
    def get(self, request):
        profile = MemberProfile.objects.filter(user=request.user).values('points', 'total_earned').first()
        membership = active_membership(request.user)
        today = Visit.objects.filter(user=request.user, day=timezone.localdate()).select_related('location', 'membership__order').first()
        return Response({
            **(profile or {'points': 0, 'total_earned': 0}),
            'points_per_visit': membership.order.points_per_visit if membership else 0,
            'plan_name': membership.order.plan_name if membership else None,
            'can_request_visit': bool(membership and not today),
            'today_visit': VisitSerializer(today).data if today else None,
            'visits': VisitSerializer(Visit.objects.filter(user=request.user).select_related('location', 'membership__order')[:20], many=True).data,
            'rewards': RewardSerializer(Reward.objects.filter(active=True), many=True).data,
            'redemptions': RedemptionSerializer(RewardRedemption.objects.filter(user=request.user)[:30], many=True).data,
            'history': EntrySerializer(LoyaltyEntry.objects.filter(user=request.user)[:30], many=True).data,
        })


class VisitInput(serializers.Serializer):
    location_id = serializers.IntegerField(min_value=1)


class RequestVisitView(APIView):
    @transaction.atomic
    def post(self, request):
        data = VisitInput(data=request.data)
        data.is_valid(raise_exception=True)
        lock_member(request.user.pk)
        now = timezone.now()
        day = timezone.localdate(now)
        location = Location.objects.filter(pk=data.validated_data['location_id']).first()
        if not location: raise NotFound('Nie znaleziono klubu.')
        # An existing request remains idempotent even if the membership expired in the meantime.
        existing = Visit.objects.filter(user=request.user, day=day).select_related('location', 'membership__order').first()
        if existing: return Response(VisitSerializer(existing).data)
        membership = active_membership(request.user, now)
        if not membership: raise PermissionDenied('Potrzebujesz opłaconego karnetu ważnego w chwili wejścia.')
        visit = Visit.objects.create(user=request.user, location=location, membership=membership,
            day=day, points=membership.order.points_per_visit)
        return Response(VisitSerializer(visit).data, status=201)


class RedemptionInput(serializers.Serializer):
    request_id = serializers.UUIDField()


class RedeemRewardView(APIView):
    @transaction.atomic
    def post(self, request, reward_id):
        data = RedemptionInput(data=request.data)
        data.is_valid(raise_exception=True)
        profile = lock_member(request.user.pk)
        existing = RewardRedemption.objects.filter(user=request.user, request_id=data.validated_data['request_id']).first()
        if existing:
            if existing.reward_id != reward_id:
                return Response({'detail': 'Ten identyfikator został już użyty do innej nagrody.'}, status=409)
            return Response(RedemptionSerializer(existing).data)
        reward = Reward.objects.select_for_update().filter(pk=reward_id, active=True).first()
        if not reward: raise NotFound('Nagroda jest niedostępna.')
        if not reward.stock: return Response({'detail': 'Ta nagroda została już wyczerpana.'}, status=409)
        if profile.points < reward.cost: return Response({'detail': 'Masz za mało punktów na tę nagrodę.'}, status=409)
        redemption = RewardRedemption.objects.create(user=request.user, reward=reward, reward_name=reward.name,
            cost=reward.cost, request_id=data.validated_data['request_id'])
        profile.points -= reward.cost
        profile.save(update_fields=['points'])
        reward.stock -= 1
        reward.save(update_fields=['stock'])
        LoyaltyEntry.objects.create(user=request.user, delta=-reward.cost, redemption=redemption,
            description=f'Nagroda: {reward.name}')
        return Response(RedemptionSerializer(redemption).data, status=201)

