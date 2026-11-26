from rest_framework import serializers
from .models import Location, Plan, GymClass, Booking, Order, Membership, Trainer, ConsultationSlot, Consultation
from .class_descriptions import class_description

class LocationSerializer(serializers.ModelSerializer):
    class Meta:
        model = Location
        fields = ['id', 'name', 'address', 'hours', 'maps_url']

class PlanSerializer(serializers.ModelSerializer):
    class Meta:
        model = Plan
        fields = ['id', 'name', 'description', 'price', 'days', 'featured', 'points_per_visit']

class ClassSerializer(serializers.ModelSerializer):
    description = serializers.SerializerMethodField()
    def get_description(self, obj): return class_description(obj)
    location = LocationSerializer(read_only=True)
    available = serializers.SerializerMethodField()
    booked = serializers.SerializerMethodField()
    def get_available(self, obj): return max(0, obj.capacity - obj.booked_count)
    def get_booked(self, obj):
        return obj.id in self.context.get('booked_ids', set())
    class Meta:
        model = GymClass
        fields = ['id', 'name', 'description', 'category', 'trainer', 'location', 'starts_at', 'duration', 'capacity', 'available', 'booked']

class BookingSerializer(serializers.ModelSerializer):
    gym_class = ClassSerializer(read_only=True)
    class Meta:
        model = Booking
        fields = ['id', 'gym_class']

class OrderSerializer(serializers.ModelSerializer):
    class Meta:
        model = Order
        fields = ['id', 'plan_name', 'amount', 'currency', 'status', 'created_at', 'points_per_visit']

class MembershipSerializer(serializers.ModelSerializer):
    plan_name = serializers.CharField(source='order.plan_name')
    points_per_visit = serializers.IntegerField(source='order.points_per_visit')
    class Meta:
        model = Membership
        fields = ['id', 'plan_name', 'starts_at', 'ends_at', 'points_per_visit']


class TrainerSerializer(serializers.ModelSerializer):
    location = LocationSerializer(read_only=True)
    class Meta:
        model = Trainer
        fields = ['id', 'slug', 'name', 'specialty', 'bio', 'qualifications', 'experience_years', 'photo_url', 'photo_source', 'location']


class ConsultationSlotSerializer(serializers.ModelSerializer):
    trainer_name = serializers.CharField(source='trainer.name', read_only=True)
    location = LocationSerializer(read_only=True)
    available = serializers.SerializerMethodField()
    booked = serializers.SerializerMethodField()
    def get_available(self, obj): return obj.reserved_count == 0
    def get_booked(self, obj): return obj.pk in self.context.get('booked_slot_ids', set())
    class Meta:
        model = ConsultationSlot
        fields = ['id', 'trainer', 'trainer_name', 'location', 'starts_at', 'duration', 'available', 'booked']


class ConsultationSerializer(serializers.ModelSerializer):
    trainer_name = serializers.CharField(source='slot.trainer.name', read_only=True)
    location = LocationSerializer(source='slot.location', read_only=True)
    starts_at = serializers.DateTimeField(source='slot.starts_at', read_only=True)
    duration = serializers.IntegerField(source='slot.duration', read_only=True)
    class Meta:
        model = Consultation
        fields = ['id', 'trainer_name', 'location', 'starts_at', 'duration']

