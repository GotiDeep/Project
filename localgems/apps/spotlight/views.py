# apps/spotlight/views.py
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.conf import settings

from .models import SpotlightRequest, PromoSpotlight
from apps.talent.models import TalentProfile
from apps.notifications.models import send_notification


@login_required
def request_spotlight(request):
    """
    Talentor submits a spotlight request to admin.
    Admin reviews → approves → talentor pays ₹2000 → goes live.
    Max 6 spots per week.
    """
    try:
        talent = TalentProfile.objects.get(user=request.user)
    except TalentProfile.DoesNotExist:
        messages.error(request, 'You need a talent profile first.')
        return redirect('/dashboard/')

    # don't let them submit multiple pending requests
    existing = SpotlightRequest.objects.filter(
        talent=talent,
        status__in=['Pending', 'Approved', 'Payment Pending', 'Active']
    ).first()

    if existing:
        messages.info(request, f'You already have a spotlight request ({existing.status}).')
        return redirect('/dashboard/')

    if request.method == 'POST':
        SpotlightRequest.objects.create(talent=talent)
        messages.success(request, 'Spotlight request submitted! Admin will review and notify you.')
        return redirect('/dashboard/')

    slots_left = PromoSpotlight.slots_remaining_this_week()
    return render(request, 'spotlight/request.html', {
        'talent':     talent,
        'slots_left': slots_left,
        'fee':        settings.SPOTLIGHT_FEE_INR,
    })
