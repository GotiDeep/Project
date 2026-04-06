# apps/spotlight/urls.py
from django.urls import path
from . import views
urlpatterns = [
    path('request/', views.request_spotlight, name='request_spotlight'),
]


# ─── Save this file as apps/events/urls.py ───────────────────────────────────
# apps/events/urls.py  (create separately if needed)
