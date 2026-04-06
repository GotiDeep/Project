from django.contrib import admin
from django.urls import path, include
from django.conf import settings
from django.conf.urls.static import static

urlpatterns = [
    #path('admin/', admin.site.urls),

    # Auth — login, register, logout, forgot password (all on single homepage card)
    path('', include('apps.users.urls')),

    # Core features
    path('talent/',        include('apps.talent.urls')),
    path('bookings/',      include('apps.bookings.urls')),
    path('payments/',      include('apps.payments.urls')),
    path('messages/',      include('apps.messaging.urls')),
    path('notifications/', include('apps.notifications.urls')),
    path('events/',        include('apps.events.urls')),
    path('reports/',       include('apps.reports.urls')),
    path('spotlight/',     include('apps.spotlight.urls')),
    path('admin-panel/',   include('apps.adminpanel.urls')),

    path('dashboard/',     include('apps.users.dashboard_urls')),
]

if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
    urlpatterns += static(settings.STATIC_URL, document_root=settings.STATIC_ROOT)
