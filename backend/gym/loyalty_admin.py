from django.contrib import admin, messages
from rest_framework.exceptions import APIException

from .models import Plan, MemberProfile, Visit, Reward, RewardRedemption, LoyaltyEntry
from .loyalty import confirm_visit, reject_visit, collect_reward


@admin.register(Plan)
class PlanAdmin(admin.ModelAdmin):
    list_display = ['name', 'price', 'days', 'points_per_visit', 'active']
    list_filter = ['active']


class ImmutableAdmin(admin.ModelAdmin):
    def get_readonly_fields(self, request, obj=None):
        return [field.name for field in self.model._meta.fields]
    def has_add_permission(self, request): return False
    def has_delete_permission(self, request, obj=None): return False


def apply_action(modeladmin, request, queryset, action):
    count = 0
    for item in queryset.iterator():
        try:
            count += bool(action(item.pk, request.user))
        except APIException as exc:
            modeladmin.message_user(request, f'{item}: {exc.detail}', messages.ERROR)
    modeladmin.message_user(request, f'Zmieniono {count} pozycji. Rozpatrzone wcześniej pozycje pominięto.', messages.INFO)


@admin.register(Visit)
class VisitAdmin(ImmutableAdmin):
    list_display = ['user', 'location', 'day', 'status', 'points', 'confirmed_by']
    list_filter = ['status', 'day', 'location']
    search_fields = ['user__username', 'user__email', 'user__first_name']
    list_select_related = ['user', 'location', 'confirmed_by']
    actions = ['confirm', 'reject']

    @admin.action(description='Potwierdź wejścia i nalicz punkty', permissions=['change'])
    def confirm(self, request, queryset): apply_action(self, request, queryset, confirm_visit)

    @admin.action(description='Odrzuć zgłoszenia bez naliczania punktów', permissions=['change'])
    def reject(self, request, queryset): apply_action(self, request, queryset, reject_visit)


@admin.register(Reward)
class RewardAdmin(admin.ModelAdmin):
    list_display = ['name', 'cost', 'stock', 'active']
    list_filter = ['active']
    search_fields = ['name', 'code']


@admin.register(RewardRedemption)
class RewardRedemptionAdmin(ImmutableAdmin):
    list_display = ['id', 'user', 'reward_name', 'cost', 'status', 'created_at']
    list_filter = ['status', 'reward']
    search_fields = ['id', 'user__email', 'user__first_name']
    list_select_related = ['user', 'reward']
    actions = ['collect']

    @admin.action(description='Potwierdź wydanie nagrody w recepcji', permissions=['change'])
    def collect(self, request, queryset): apply_action(self, request, queryset, collect_reward)


@admin.register(MemberProfile)
class MemberProfileAdmin(ImmutableAdmin):
    list_display = ['user', 'points', 'total_earned', 'avatar_set']
    search_fields = ['user__email', 'user__first_name']
    exclude = ['avatar']
    def get_readonly_fields(self, request, obj=None):
        return ['user', 'points', 'total_earned', 'avatar_set', 'avatar_version']


@admin.register(LoyaltyEntry)
class LoyaltyEntryAdmin(ImmutableAdmin):
    list_display = ['user', 'delta', 'description', 'created_at']
    search_fields = ['user__email', 'description']
    list_select_related = ['user']

