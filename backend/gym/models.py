import uuid
from django.conf import settings
from django.db import models

class Location(models.Model):
    name = models.CharField(max_length=100)
    address = models.CharField(max_length=200)
    hours = models.CharField(max_length=100)
    maps_url = models.URLField()
    def __str__(self): return self.name

class Plan(models.Model):
    points_per_visit = models.PositiveIntegerField(default=10)
    name = models.CharField(max_length=80)
    description = models.CharField(max_length=250)
    price = models.DecimalField(max_digits=8, decimal_places=2)
    days = models.PositiveIntegerField()
    featured = models.BooleanField(default=False)
    active = models.BooleanField(default=True)
    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(price__gt=0, days__gt=0), name='positive_plan_price_days')]
    def __str__(self): return self.name

class GymClass(models.Model):
    description = models.TextField(blank=True, default='')
    demo_key = models.CharField(max_length=80, unique=True, null=True, blank=True, editable=False)
    name = models.CharField(max_length=100)
    category = models.CharField(max_length=50)
    trainer = models.CharField(max_length=100)
    location = models.ForeignKey(Location, on_delete=models.PROTECT)
    starts_at = models.DateTimeField()
    duration = models.PositiveIntegerField(default=60)
    capacity = models.PositiveIntegerField(default=16)
    class Meta:
        ordering = ['starts_at']
        constraints = [models.CheckConstraint(condition=models.Q(capacity__gt=0, duration__gt=0), name='positive_class_capacity_duration')]
    def __str__(self): return f'{self.name} · {self.starts_at:%d.%m %H:%M}'

class Order(models.Model):
    points_per_visit = models.PositiveIntegerField(default=10)
    class Status(models.TextChoices):
        PENDING = 'pending', 'Oczekuje'
        PAID = 'paid', 'Opłacone'
        FAILED = 'failed', 'Nieudane'
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    plan = models.ForeignKey(Plan, on_delete=models.PROTECT)
    plan_name = models.CharField(max_length=80)
    days = models.PositiveIntegerField()
    amount = models.DecimalField(max_digits=8, decimal_places=2)
    currency = models.CharField(max_length=3, default='pln')
    status = models.CharField(max_length=10, choices=Status.choices, default=Status.PENDING)
    stripe_session_id = models.CharField(max_length=255, unique=True, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        ordering = ['-created_at']

class Membership(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    order = models.OneToOneField(Order, on_delete=models.PROTECT)
    starts_at = models.DateTimeField()
    ends_at = models.DateTimeField()
    class Meta:
        constraints = [models.CheckConstraint(condition=models.Q(ends_at__gt=models.F('starts_at')), name='membership_positive_interval')]

class Booking(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    gym_class = models.ForeignKey(GymClass, on_delete=models.CASCADE, related_name='bookings')
    created_at = models.DateTimeField(auto_now_add=True)
    class Meta:
        constraints = [models.UniqueConstraint(fields=['user', 'gym_class'], name='unique_user_class')]


class Trainer(models.Model):
    slug = models.SlugField(unique=True)
    name = models.CharField(max_length=100)
    specialty = models.CharField(max_length=100)
    bio = models.TextField()
    qualifications = models.JSONField(default=list)
    experience_years = models.PositiveIntegerField(default=1)
    photo_url = models.URLField()
    photo_source = models.URLField()
    location = models.ForeignKey(Location, on_delete=models.PROTECT)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ['id']

    def __str__(self): return self.name


class ConsultationSlot(models.Model):
    trainer = models.ForeignKey(Trainer, on_delete=models.PROTECT, related_name='slots')
    location = models.ForeignKey(Location, on_delete=models.PROTECT)
    starts_at = models.DateTimeField()
    duration = models.PositiveIntegerField(default=30)
    active = models.BooleanField(default=True)

    class Meta:
        ordering = ['starts_at', 'trainer_id']
        constraints = [
            models.UniqueConstraint(fields=['trainer', 'starts_at'], name='unique_trainer_consultation_slot'),
            models.CheckConstraint(condition=models.Q(duration__gt=0), name='positive_consultation_duration'),
        ]

    def __str__(self): return f'{self.trainer} · {self.starts_at:%d.%m %H:%M}'


class Consultation(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    slot = models.OneToOneField(ConsultationSlot, on_delete=models.PROTECT, related_name='consultation')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ['slot__starts_at']

    def __str__(self): return f'{self.user} · {self.slot}'


class MemberProfile(models.Model):
    user = models.OneToOneField(settings.AUTH_USER_MODEL, on_delete=models.CASCADE)
    avatar = models.BinaryField(default=bytes, blank=True)
    avatar_set = models.BooleanField(default=False)
    avatar_version = models.UUIDField(default=uuid.uuid4, editable=False)
    points = models.PositiveIntegerField(default=0)
    total_earned = models.PositiveIntegerField(default=0)

    class Meta:
        verbose_name = 'profil klubowicza'
        verbose_name_plural = 'profile klubowiczów'

    def __str__(self): return str(self.user)


class Visit(models.Model):
    class Status(models.TextChoices):
        PENDING = 'pending', 'Oczekuje na recepcję'
        CONFIRMED = 'confirmed', 'Potwierdzone'
        REJECTED = 'rejected', 'Odrzucone'
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    location = models.ForeignKey(Location, on_delete=models.PROTECT)
    membership = models.ForeignKey(Membership, on_delete=models.PROTECT)
    day = models.DateField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.PENDING)
    points = models.PositiveIntegerField()
    created_at = models.DateTimeField(auto_now_add=True)
    confirmed_at = models.DateTimeField(null=True, blank=True)
    confirmed_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='confirmed_visits')

    class Meta:
        verbose_name = 'wejście'
        verbose_name_plural = 'wejścia'
        ordering = ['-created_at']
        constraints = [models.UniqueConstraint(fields=['user', 'day'], name='one_loyalty_visit_per_day')]

    def __str__(self): return f'{self.user} · {self.day} · {self.get_status_display()}'


class Reward(models.Model):
    code = models.SlugField(unique=True)
    name = models.CharField(max_length=100)
    description = models.CharField(max_length=300)
    cost = models.PositiveIntegerField()
    stock = models.PositiveIntegerField(default=50)
    active = models.BooleanField(default=True)

    class Meta:
        verbose_name = 'nagroda'
        verbose_name_plural = 'nagrody'
        ordering = ['cost', 'id']
        constraints = [models.CheckConstraint(condition=models.Q(cost__gt=0), name='positive_reward_cost')]

    def __str__(self): return f'{self.name} · {self.cost} pkt'


class RewardRedemption(models.Model):
    class Status(models.TextChoices):
        READY = 'ready', 'Do odbioru'
        COLLECTED = 'collected', 'Odebrane'
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    request_id = models.UUIDField()
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    reward = models.ForeignKey(Reward, on_delete=models.PROTECT)
    reward_name = models.CharField(max_length=100)
    cost = models.PositiveIntegerField()
    status = models.CharField(max_length=12, choices=Status.choices, default=Status.READY)
    created_at = models.DateTimeField(auto_now_add=True)
    collected_at = models.DateTimeField(null=True, blank=True)
    collected_by = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='collected_rewards')

    class Meta:
        verbose_name = 'odbiór nagrody'
        verbose_name_plural = 'odbiory nagród'
        ordering = ['-created_at']
        constraints = [models.UniqueConstraint(fields=['user', 'request_id'], name='unique_user_redemption_request')]

    def __str__(self): return f'{self.user} · {self.reward_name} · {self.id}'


class LoyaltyEntry(models.Model):
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    delta = models.IntegerField()
    description = models.CharField(max_length=200)
    visit = models.OneToOneField(Visit, on_delete=models.PROTECT, null=True, blank=True)
    redemption = models.OneToOneField(RewardRedemption, on_delete=models.PROTECT, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = 'operacja punktowa'
        verbose_name_plural = 'historia punktów'
        ordering = ['-created_at']
        constraints = [models.CheckConstraint(condition=(
            models.Q(visit__isnull=False, redemption__isnull=True, delta__gte=0) |
            models.Q(visit__isnull=True, redemption__isnull=False, delta__lt=0)
        ), name='valid_loyalty_entry_source')]

