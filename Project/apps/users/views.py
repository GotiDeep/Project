import random
import string
from datetime import timedelta

from django.contrib import messages, auth
from django.contrib.auth import login, logout, authenticate
from django.contrib.auth.decorators import login_required
from django.http import JsonResponse
from django.shortcuts import render, redirect
from django.utils import timezone
from django.views.decorators.http import require_POST

from .models import User, OTPToken
from apps.talent.models import TalentProfile
from apps.spotlight.models import SpotlightRequest


def homepage(request):
    """
    The main landing page.
    Login / Register / Forgot Password all live here as animated card overlays.
    No separate pages for auth — single page card system as required.
    """
    if request.user.is_authenticated:
        return redirect('dashboard')

    # grab active spotlights for the homepage spotlight carousel
    from apps.spotlight.models import PromoSpotlight
    spotlights = PromoSpotlight.objects.filter(
        is_active=True,
        start_date__lte=timezone.now(),
        end_date__gte=timezone.now()
    ).select_related('talent__user')[:6]

    from apps.talent.models import TalentCategory
    categories = TalentCategory.objects.filter(is_active=True)

    return render(request, 'home.html', {
        'spotlights':  spotlights,
        'categories':  categories,
    })


def register_view(request):
    if request.method != 'POST':
        return redirect('/')

    name       = request.POST.get('name', '').strip()
    email      = request.POST.get('email', '').strip() or None
    phone      = request.POST.get('phone', '').strip() or None
    password   = request.POST.get('password', '')
    confirm_pw = request.POST.get('confirm_password', '')
    avatar_id  = int(request.POST.get('avatar_id', 1))
    want_talent = request.POST.get('register_as_talent') == 'on'

    if password != confirm_pw:
        messages.error(request, 'Passwords do not match.')
        return redirect('/?auth=register')

    if not email and not phone:
        messages.error(request, 'Please provide an email or phone number.')
        return redirect('/?auth=register')

    if email and User.objects.filter(email=email).exists():
        messages.error(request, 'An account with this email already exists.')
        return redirect('/?auth=register')

    if phone and User.objects.filter(phone=phone).exists():
        messages.error(request, 'An account with this phone number already exists.')
        return redirect('/?auth=register')

    user = User.objects.create_user(
        password=password,
        email=email,
        phone=phone,
        name=name,
        avatar_id=avatar_id,
        is_talentor=want_talent,
        is_client=True,
        active_role='Talentor' if want_talent else 'Client',
    )

    # if registering as talent, create blank talent profile right away
    if want_talent:
        TalentProfile.objects.create(user=user)

    login(request, user, backend='apps.users.backends.EmailOrPhoneBackend')
    messages.success(request, f'Welcome to LocalGems, {user.name}!')
    return redirect('dashboard')


def login_view(request):
    if request.method != 'POST':
        return redirect('/')

    username = request.POST.get('username', '').strip()
    password = request.POST.get('password', '')

    user = authenticate(request, username=username, password=password)
    if user:
        login(request, user)
        next_url = request.GET.get('next', '/dashboard/')
        return redirect(next_url)

    messages.error(request, 'Invalid credentials. Please try again.')
    return redirect('/?auth=login')


@login_required
def logout_view(request):
    logout(request)
    return redirect('/')


@login_required
@require_POST
def switch_role(request):
    """
    Handles the Talentor ↔ Client role switch from the navbar toggle.
    The frontend shows a confirmation popup before calling this endpoint.
    """
    user = request.user
    target_role = request.POST.get('target_role')

    if target_role == 'Talentor':
        if not user.is_talentor:
            # promote them to talentor and create a blank profile
            user.is_talentor = True
            user.save(update_fields=['is_talentor'])
            TalentProfile.objects.get_or_create(user=user)
        user.active_role = 'Talentor'
        user.save(update_fields=['active_role'])
        msg = f'Switched to Talentor mode. Welcome, {user.name}!'

    elif target_role == 'Client':
        user.active_role = 'Client'
        user.save(update_fields=['active_role'])
        msg = 'Switched to Client mode.'

    else:
        return JsonResponse({'ok': False, 'error': 'Invalid role'}, status=400)

    if request.headers.get('x-requested-with') == 'XMLHttpRequest':
        return JsonResponse({'ok': True, 'message': msg, 'active_role': user.active_role})

    messages.success(request, msg)
    return redirect(request.META.get('HTTP_REFERER', '/dashboard/'))


@login_required
def dashboard(request):
    user = request.user
    ctx = {'user': user}

    if user.active_role == 'Talentor' and user.is_talentor:
        try:
            profile = TalentProfile.objects.get(user=user)
        except TalentProfile.DoesNotExist:
            profile = TalentProfile.objects.create(user=user)

        from apps.bookings.models import Booking
        from apps.spotlight.models import SpotlightRequest

        ctx.update({
            'profile':         profile,
            'recent_bookings': Booking.objects.filter(talent=profile).order_by('-created_at')[:5],
            'spotlight_req':   SpotlightRequest.objects.filter(talent=profile).order_by('-created_at').first(),
        })
        return render(request, 'dashboard/talentor.html', ctx)

    else:
        from apps.bookings.models import Booking
        ctx.update({
            'recent_bookings': Booking.objects.filter(user=user).order_by('-created_at')[:5],
        })
        return render(request, 'dashboard/client.html', ctx)


def forgot_password(request):
    if request.method != 'POST':
        return redirect('/?auth=forgot')

    contact = request.POST.get('contact', '').strip()
    if not contact:
        messages.error(request, 'Please enter your email or phone.')
        return redirect('/?auth=forgot')

    if '@' in contact:
        user = User.objects.filter(email=contact).first()
    else:
        user = User.objects.filter(phone=contact).first()

    if not user:
        # don't reveal if account exists — just show a generic message
        messages.info(request, 'If an account exists, a reset code has been sent.')
        return redirect('/?auth=forgot')

    otp = ''.join(random.choices(string.digits, k=6))
    OTPToken.objects.create(
        user=user,
        contact=contact,
        otp_code=otp,
        purpose='Password Reset',
        expires_at=timezone.now() + timedelta(minutes=15),
    )

    # in production wire up actual email/SMS here
    messages.info(request, f'Reset code sent. [Dev mode: {otp}]')
    return redirect(f'/?auth=reset&contact={contact}')


def reset_password(request):
    if request.method != 'POST':
        return redirect('/')

    contact   = request.POST.get('contact', '').strip()
    otp_code  = request.POST.get('otp_code', '').strip()
    new_pw    = request.POST.get('new_password', '')
    confirm   = request.POST.get('confirm_password', '')

    if new_pw != confirm:
        messages.error(request, 'Passwords do not match.')
        return redirect(f'/?auth=reset&contact={contact}')

    token = OTPToken.objects.filter(
        contact=contact,
        otp_code=otp_code,
        purpose='Password Reset',
        is_used=False,
        expires_at__gt=timezone.now(),
    ).first()

    if not token:
        messages.error(request, 'Invalid or expired reset code.')
        return redirect(f'/?auth=reset&contact={contact}')

    token.is_used = True
    token.save()

    token.user.set_password(new_pw)
    token.user.save()

    messages.success(request, 'Password reset successful. Please log in.')
    return redirect('/?auth=login')


@login_required
def profile_edit(request):
    """Edit basic profile info — works for both Clients and Talentors."""
    user = request.user
    talent_profile = None
    if user.is_talentor:
        try:
            talent_profile = TalentProfile.objects.get(user=user)
        except TalentProfile.DoesNotExist:
            talent_profile = TalentProfile.objects.create(user=user)

    if request.method == 'POST':
        # Update user fields
        user.name    = request.POST.get('name', user.name).strip() or user.name
        user.city    = request.POST.get('city', '').strip()
        user.state   = request.POST.get('state', '').strip()
        user.country = request.POST.get('country', '').strip()
        avatar_id    = request.POST.get('avatar_id')
        if avatar_id and avatar_id.isdigit():
            user.avatar_id = int(avatar_id)
        user.save()

        # Update talent profile fields if applicable
        if talent_profile:
            talent_profile.bio                = request.POST.get('bio', '').strip()
            talent_profile.experience_years   = int(request.POST.get('experience_years') or 0)
            talent_profile.experience_details = request.POST.get('experience_details', '').strip()
            talent_profile.availability       = request.POST.get('availability', '').strip()
            hourly_rate = request.POST.get('hourly_rate') or 0
            talent_profile.hourly_rate        = hourly_rate
            is_available = request.POST.get('is_available') == 'on'
            talent_profile.is_available       = is_available
            talent_profile.save()

        messages.success(request, 'Profile updated successfully!')
        return redirect('/dashboard/profile/edit/')

    return render(request, 'dashboard/profile_edit.html', {
        'talent_profile': talent_profile,
    })


@login_required
def portfolio(request):
    """Manage portfolio media items for Talentors."""
    from apps.talent.models import PortfolioMedia

    user = request.user
    if not user.is_talentor:
        messages.info(request, 'Portfolio is available for Talentors only.')
        return redirect('/dashboard/')

    try:
        talent_profile = TalentProfile.objects.get(user=user)
    except TalentProfile.DoesNotExist:
        talent_profile = TalentProfile.objects.create(user=user)

    if request.method == 'POST':
        action = request.POST.get('action', 'add')

        if action == 'delete':
            item_id = request.POST.get('item_id')
            PortfolioMedia.objects.filter(pk=item_id, talent=talent_profile).delete()
            messages.success(request, 'Portfolio item removed.')
        else:
            media_url = request.POST.get('media_url', '').strip()
            if media_url:
                PortfolioMedia.objects.create(
                    talent=talent_profile,
                    media_type=request.POST.get('media_type', 'Image'),
                    media_url=media_url,
                    thumbnail_url=request.POST.get('thumbnail_url', '').strip(),
                    title=request.POST.get('title', '').strip(),
                    description=request.POST.get('description', '').strip(),
                    is_featured=request.POST.get('is_featured') == 'on',
                )
                messages.success(request, 'Portfolio item added!')
            else:
                messages.error(request, 'Media URL is required.')

        return redirect('/dashboard/portfolio/')

    items = PortfolioMedia.objects.filter(talent=talent_profile).order_by('-is_featured', '-created_at')
    return render(request, 'dashboard/portfolio.html', {
        'items': items,
        'talent_profile': talent_profile,
    })
