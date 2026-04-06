# apps/reports/views.py
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.shortcuts import get_object_or_404, redirect

from .models import Report
from apps.talent.models import TalentProfile


@login_required
def submit_report(request):
    if request.method != 'POST':
        return redirect('/')

    reported_talent_id = request.POST.get('reported_talent_id')
    reason             = request.POST.get('reason', 'Other')
    description        = request.POST.get('description', '').strip()

    talent = get_object_or_404(TalentProfile, pk=reported_talent_id)

    Report.objects.create(
        reported_by=request.user,
        reported_talent=talent,
        reported_user=talent.user,
        reason=reason,
        description=description,
    )

    messages.success(request, 'Report submitted. Our team will review it shortly.')
    return redirect(f'/talent/{talent.pk}/')
