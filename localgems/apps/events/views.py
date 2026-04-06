# apps/events/views.py
from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.shortcuts import get_object_or_404, redirect, render

from .models import EventRequest
from apps.talent.models import TalentCategory


def event_list(request):
    """Public listing of open event requests."""
    qs = EventRequest.objects.select_related('user', 'category').filter(status='Open')

    # Category filter
    category_id = request.GET.get('category')
    if category_id:
        qs = qs.filter(category_id=category_id)

    # Expertise filter
    expertise = request.GET.get('expertise')
    if expertise:
        qs = qs.filter(expertise_required=expertise)

    # Text search
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(
            Q(title__icontains=q) |
            Q(description__icontains=q) |
            Q(location__icontains=q)
        )

    paginator = Paginator(qs, 12)
    page = paginator.get_page(request.GET.get('page'))

    categories = TalentCategory.objects.filter(is_active=True)

    return render(request, 'events/list.html', {
        'events':          page,
        'categories':      categories,
        'active_category': category_id,
        'total_count':     qs.count(),
    })


@login_required
def event_create(request):
    """Allow logged-in users (clients) to post an event request."""
    categories = TalentCategory.objects.filter(is_active=True)

    if request.method == 'POST':
        title = request.POST.get('title', '').strip()
        description = request.POST.get('description', '').strip()
        event_date = request.POST.get('event_date', '').strip()
        location = request.POST.get('location', '').strip()
        budget_min = request.POST.get('budget_min') or 0
        budget_max = request.POST.get('budget_max') or 0
        expertise = request.POST.get('expertise_required', 'Beginner')
        category_id = request.POST.get('category') or None

        if not title or not event_date:
            messages.error(request, 'Title and event date are required.')
            return render(request, 'events/create.html', {'categories': categories})

        EventRequest.objects.create(
            user=request.user,
            title=title,
            description=description,
            event_date=event_date,
            location=location,
            budget_min=budget_min,
            budget_max=budget_max,
            expertise_required=expertise,
            category_id=category_id,
        )
        messages.success(request, 'Your event request has been posted!')
        return redirect('/events/')

    return render(request, 'events/create.html', {'categories': categories})
