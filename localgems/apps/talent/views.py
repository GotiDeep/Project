from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db.models import Q
from django.http import JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone

from .models import TalentProfile, TalentCategory, TalentSkill, PortfolioMedia, CategoryRequest
from apps.bookings.models import Review
from apps.spotlight.models import PromoSpotlight


def talent_listing(request):
    qs = TalentProfile.objects.select_related('user').prefetch_related('skills__category')

    # category filter
    category_id = request.GET.get('category')
    if category_id:
        qs = qs.filter(skills__category_id=category_id)

    # expertise filter
    expertise = request.GET.get('expertise')
    if expertise:
        qs = qs.filter(skills__expertise_level=expertise)

    # text search
    q = request.GET.get('q', '').strip()
    if q:
        qs = qs.filter(
            Q(user__name__icontains=q) |
            Q(user__city__icontains=q) |
            Q(bio__icontains=q)
        )

    # sorting
    sort = request.GET.get('sort', 'rating')
    sort_map = {
        'rating':   '-avg_rating',
        'bookings': '-total_bookings',
        'rate_low': 'hourly_rate',
        'newest':   '-created_at',
    }
    qs = qs.order_by(sort_map.get(sort, '-avg_rating')).distinct()

    # annotate spotlight flag
    now = timezone.now()
    spotlight_ids = set(
        PromoSpotlight.objects.filter(
            is_active=True, start_date__lte=now, end_date__gte=now
        ).values_list('talent_id', flat=True)
    )
    for t in qs:
        t.is_spotlight = t.pk in spotlight_ids

    paginator = Paginator(qs, 20)   # 20 per page = 4 rows of 5
    page      = paginator.get_page(request.GET.get('page'))

    categories = TalentCategory.objects.filter(is_active=True)

    return render(request, 'talent/listing.html', {
        'talents':          page,
        'categories':       categories,
        'active_category':  category_id,
        'total_count':      qs.count(),
    })


def talent_detail(request, pk):
    talent    = get_object_or_404(TalentProfile.objects.select_related('user'), pk=pk)
    portfolio = PortfolioMedia.objects.filter(talent=talent).order_by('-is_featured', '-created_at')
    reviews   = Review.objects.filter(talent=talent).select_related('user').order_by('-created_at')

    is_saved = False
    if request.user.is_authenticated:
        from apps.bookings.models import SavedFavorite
        is_saved = SavedFavorite.objects.filter(user=request.user, talent=talent).exists()

    now = timezone.now()
    is_spotlight = PromoSpotlight.objects.filter(
        talent=talent, is_active=True,
        start_date__lte=now, end_date__gte=now
    ).exists()

    return render(request, 'talent/detail.html', {
        'talent':       talent,
        'portfolio':    portfolio,
        'reviews':      reviews,
        'is_saved':     is_saved,
        'is_spotlight': is_spotlight,
    })


@login_required
def save_talent(request, pk):
    if request.method != 'POST':
        return redirect(f'/talent/{pk}/')

    talent = get_object_or_404(TalentProfile, pk=pk)
    from apps.bookings.models import SavedFavorite
    obj, created = SavedFavorite.objects.get_or_create(user=request.user, talent=talent)
    if not created:
        obj.delete()

    return redirect(f'/talent/{pk}/')


@login_required
def request_category(request):
    if request.method == 'POST':
        name = request.POST.get('category_name', '').strip()
        desc = request.POST.get('description', '').strip()
        if name:
            CategoryRequest.objects.create(
                requested_by=request.user,
                category_name=name,
                description=desc,
            )
            from django.contrib import messages
            messages.success(request, 'Category request submitted. Admin will review it shortly.')
    return redirect('/dashboard/')
