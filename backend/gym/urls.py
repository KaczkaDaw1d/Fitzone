from django.urls import path
from . import views
from .consultations import TrainersView, ReserveConsultationView, CancelConsultationView
from .avatars import AvatarView
from .loyalty import LoyaltyView, RequestVisitView, RedeemRewardView
urlpatterns = [
    path('account/avatar/', AvatarView.as_view()),
    path('loyalty/', LoyaltyView.as_view()),
    path('loyalty/visits/', RequestVisitView.as_view()),
    path('loyalty/rewards/<int:reward_id>/redeem/', RedeemRewardView.as_view()),
    path('trainers/', TrainersView.as_view()),
    path('consultation-slots/<int:slot_id>/reserve/', ReserveConsultationView.as_view()),
    path('consultations/<int:consultation_id>/', CancelConsultationView.as_view()),
    path('health/', views.health), path('csrf/', views.csrf),
    path('auth/register/', views.RegisterView.as_view()), path('auth/login/', views.LoginView.as_view()),
    path('auth/logout/', views.LogoutView.as_view()), path('me/', views.MeView.as_view()),
    path('auth/password/', views.ChangePasswordView.as_view()),
    path('catalog/', views.CatalogView.as_view()),
    path('classes/<int:class_id>/book/', views.BookingView.as_view()),
    path('bookings/<int:booking_id>/', views.CancelBookingView.as_view()),
    path('checkout/', views.CheckoutView.as_view()), path('stripe/webhook/', views.stripe_webhook),
]

