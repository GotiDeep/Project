from django.contrib.auth.decorators import login_required
from django.core.mail import send_mail
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.conf import settings
from django.contrib import messages

from apps.spotlight.models import SpotlightRequest, PromoSpotlight
from apps.talent.models import TalentCategory, CategoryRequest
from apps.reports.models import Report
from apps.users.models import User
from apps.notifications.models import send_notification
from .models import AdminLog


def admin_required(view_func):
    """Simple decorator — only users with role=Admin can access admin panel."""
    from functools import wraps
    @wraps(view_func)
    @login_required
    def wrapper(request, *args, **kwargs):
        if request.user.role != 'Admin':
            messages.error(request, 'Access denied.')
            return redirect('/dashboard/')
        return view_func(request, *args, **kwargs)
    return wrapper


@admin_required
def dashboard(request):
    ctx = {
        'pending_spotlights':  SpotlightRequest.objects.filter(status='Pending').count(),
        'pending_categories':  CategoryRequest.objects.filter(status='Pending').count(),
        'pending_reports':     Report.objects.filter(status='Pending').count(),
        'total_users':         User.objects.count(),
        'recent_logs':         AdminLog.objects.select_related('admin').order_by('-created_at')[:10],
    }
    return render(request, 'admin/dashboard.html', ctx)


# ─── SPOTLIGHT MANAGEMENT ─────────────────────────────────────────────────────

@admin_required
def spotlight_list(request):
    requests = SpotlightRequest.objects.select_related('talent__user').order_by('-created_at')
    return render(request, 'admin/spotlight_list.html', {'requests': requests})


@admin_required
def spotlight_approve(request, pk):
    spot_req = get_object_or_404(SpotlightRequest, pk=pk)

    if PromoSpotlight.slots_remaining_this_week() == 0:
        messages.warning(request, 'No spotlight slots remaining this week.')
        return redirect('/admin-panel/spotlight/')

    spot_req.status      = 'Approved'
    spot_req.reviewed_by = request.user
    spot_req.reviewed_at = timezone.now()
    spot_req.save()

    # send email notification to talent
    talent_email = spot_req.talent.user.email
    if talent_email:
        send_mail(
            subject='Your LocalGems Spotlight Request is Approved!',
            message=(
                f'Hi {spot_req.talent.user.name},\n\n'
                f'Great news! Your profile has been verified and approved for Spotlight.\n\n'
                f'Please complete your payment of ₹{settings.SPOTLIGHT_FEE_INR} as soon as possible '
                f'to secure your slot. Only 6 spotlight slots are available per week and they fill up fast.\n\n'
                f'Login to LocalGems and go to your dashboard to complete payment.\n\n'
                f'— The LocalGems Team'
            ),
            from_email=settings.DEFAULT_FROM_EMAIL,
            recipient_list=[talent_email],
            fail_silently=True,
        )

    send_notification(
        user=spot_req.talent.user,
        notif_type='Spotlight',
        title='Spotlight Approved!',
        body=f'Your spotlight request has been approved. Please pay ₹{settings.SPOTLIGHT_FEE_INR} to go live.',
        reference_id=spot_req.pk,
        reference_type='SpotlightRequest',
    )

    _log(request, 'Spotlight Approved', 'SpotlightRequest', spot_req.pk,
         f'Approved spotlight for {spot_req.talent.user.name}')

    messages.success(request, f'Spotlight approved for {spot_req.talent.user.name}. Email sent.')
    return redirect('/admin-panel/spotlight/')


@admin_required
def spotlight_reject(request, pk):
    spot_req = get_object_or_404(SpotlightRequest, pk=pk)
    note = request.POST.get('admin_note', '').strip()

    spot_req.status      = 'Rejected'
    spot_req.admin_note  = note
    spot_req.reviewed_by = request.user
    spot_req.reviewed_at = timezone.now()
    spot_req.save()

    send_notification(
        user=spot_req.talent.user,
        notif_type='Spotlight',
        title='Spotlight Request Update',
        body=note or 'Your spotlight request was not approved this time.',
        reference_id=spot_req.pk,
        reference_type='SpotlightRequest',
    )

    _log(request, 'Spotlight Rejected', 'SpotlightRequest', spot_req.pk,
         f'Rejected spotlight for {spot_req.talent.user.name}')

    messages.info(request, 'Spotlight request rejected.')
    return redirect('/admin-panel/spotlight/')


# ─── CATEGORY MANAGEMENT ──────────────────────────────────────────────────────

@admin_required
def category_requests(request):
    reqs = CategoryRequest.objects.select_related('requested_by').order_by('-created_at')
    return render(request, 'admin/category_requests.html', {'requests': reqs})


@admin_required
def category_approve(request, pk):
    cat_req = get_object_or_404(CategoryRequest, pk=pk)

    # create the actual category
    TalentCategory.objects.get_or_create(
        category_name=cat_req.category_name,
        defaults={'description': cat_req.description, 'is_active': True}
    )

    cat_req.status      = 'Approved'
    cat_req.reviewed_by = request.user
    cat_req.reviewed_at = timezone.now()
    cat_req.save()

    send_notification(
        user=cat_req.requested_by,
        notif_type='System',
        title='Category Request Approved',
        body=f'"{cat_req.category_name}" has been added to the platform.',
    )

    _log(request, 'Category Approved', 'CategoryRequest', cat_req.pk,
         f'Added category: {cat_req.category_name}')

    messages.success(request, f'Category "{cat_req.category_name}" approved and added.')
    return redirect('/admin-panel/categories/')


@admin_required
def category_reject(request, pk):
    cat_req = get_object_or_404(CategoryRequest, pk=pk)
    note = request.POST.get('admin_note', '').strip()

    cat_req.status      = 'Rejected'
    cat_req.admin_note  = note
    cat_req.reviewed_by = request.user
    cat_req.reviewed_at = timezone.now()
    cat_req.save()

    send_notification(
        user=cat_req.requested_by,
        notif_type='System',
        title='Category Request Update',
        body=note or f'Your request for "{cat_req.category_name}" was not approved.',
    )

    _log(request, 'Category Rejected', 'CategoryRequest', cat_req.pk,
         f'Rejected category: {cat_req.category_name}')

    messages.info(request, 'Category request rejected.')
    return redirect('/admin-panel/categories/')


# ─── REPORT MANAGEMENT ────────────────────────────────────────────────────────

@admin_required
def reports_list(request):
    reports = Report.objects.select_related('reported_by', 'reported_user', 'reported_talent__user')\
                            .order_by('-created_at')
    return render(request, 'admin/reports.html', {'reports': reports})


@admin_required
def report_resolve(request, pk):
    report = get_object_or_404(Report, pk=pk)
    note   = request.POST.get('admin_notes', '').strip()
    action = request.POST.get('action', 'resolve')

    report.admin_notes  = note
    report.resolved_at  = timezone.now()
    report.status       = 'Resolved' if action == 'resolve' else 'Dismissed'
    report.save()

    _log(request, 'Report Resolved', 'Report', report.pk,
         f'Report #{report.pk} marked as {report.status}')

    messages.success(request, f'Report marked as {report.status}.')
    return redirect('/admin-panel/reports/')


# ─── USER MANAGEMENT ──────────────────────────────────────────────────────────

@admin_required
def user_list(request):
    users = User.objects.order_by('-created_at')
    return render(request, 'admin/users.html', {'users': users})


@admin_required
def ban_user(request, pk):
    user = get_object_or_404(User, pk=pk)
    if user.role == 'Admin':
        messages.error(request, 'Cannot ban an admin account.')
        return redirect('/admin-panel/users/')

    user.is_active = False
    user.save(update_fields=['is_active'])

    _log(request, 'User Banned', 'User', user.pk, f'Banned user: {user.name}')
    messages.success(request, f'{user.name} has been banned.')
    return redirect('/admin-panel/users/')


# ─── INTERNAL HELPER ──────────────────────────────────────────────────────────

def _log(request, action_type, target_type, target_id, description=''):
    """Write an entry to the admin audit log."""
    ip = (request.META.get('HTTP_X_FORWARDED_FOR') or
          request.META.get('REMOTE_ADDR') or '')
    if ',' in ip:
        ip = ip.split(',')[0].strip()

    AdminLog.objects.create(
        admin=request.user,
        action_type=action_type,
        target_type=target_type,
        target_id=target_id,
        description=description,
        ip_address=ip or None,
    )
