# apps/users/dashboard_urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('',               views.dashboard,    name='dashboard'),
    path('profile/edit/',  views.profile_edit, name='profile_edit'),
    path('portfolio/',     views.portfolio,    name='portfolio'),
]
