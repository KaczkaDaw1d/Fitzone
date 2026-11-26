from datetime import timedelta

from django.contrib.auth import get_user_model
from django.db import transaction
from django.db.models import Count
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework.permissions import AllowAny
from rest_framework.response import Response
from rest_framework.views import APIView

from .models import Trainer, ConsultationSlot, Consultation
from .serializers import TrainerSerializer, ConsultationSlotSerializer


class TrainersView(APIView):
    permission_classes = [AllowAny]

    def get(self, request):
        now = timezone.now()
        slots = ConsultationSlot.objects.filter(active=True, trainer__active=True,
            starts_at__gt=now, starts_at__lt=now + timedelta(days=21)).select_related('trainer', 'location').annotate(
                reserved_count=Count('consultation'))[:200]
        booked = set(Consultation.objects.filter(user=request.user, slot__starts_at__gt=now).values_list('slot_id', flat=True)) if request.user.is_authenticated else set()
        return Response({
            'trainers': TrainerSerializer(Trainer.objects.filter(active=True).select_related('location'), many=True).data,
            'slots': ConsultationSlotSerializer(slots, many=True, context={'booked_slot_ids': booked}).data,
        })


class ReserveConsultationView(APIView):
    @transaction.atomic
    def post(self, request, slot_id):
        # Serializing a user's requests also prevents simultaneous overlapping bookings.
        get_user_model().objects.select_for_update().get(pk=request.user.pk)
        slot = get_object_or_404(ConsultationSlot.objects.select_for_update(), pk=slot_id, active=True, trainer__active=True)
        if slot.starts_at <= timezone.now():
            return Response({'detail': 'Ten termin już minął.'}, status=400)
        if Consultation.objects.filter(slot=slot).exists():
            return Response({'detail': 'Ten termin jest już zajęty. Wybierz inny.'}, status=409)
        end = slot.starts_at + timedelta(minutes=slot.duration)
        other_bookings = Consultation.objects.filter(user=request.user, slot__starts_at__lt=end,
            slot__starts_at__gte=slot.starts_at - timedelta(days=1)).select_related('slot')
        if any(item.slot.starts_at + timedelta(minutes=item.slot.duration) > slot.starts_at for item in other_bookings):
            return Response({'detail': 'Masz już konsultację w tym czasie. Wybierz inną godzinę.'}, status=409)
        booking = Consultation.objects.create(user=request.user, slot=slot)
        return Response({'id': booking.pk, 'detail': 'Konsultacja została zarezerwowana.'}, status=201)


class CancelConsultationView(APIView):
    @transaction.atomic
    def delete(self, request, consultation_id):
        booking = get_object_or_404(Consultation, pk=consultation_id, user=request.user)
        slot = ConsultationSlot.objects.select_for_update().get(pk=booking.slot_id)
        if slot.starts_at <= timezone.now():
            return Response({'detail': 'Nie można anulować rozpoczętej konsultacji.'}, status=400)
        booking.delete()
        return Response(status=204)

