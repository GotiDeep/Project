# apps/users/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('',                views.homepage,         name='home'),
    path('register/',       views.register_view,    name='register'),
    path('login/',          views.login_view,        name='login'),
    path('logout/',         views.logout_view,       name='logout'),
    path('switch-role/',    views.switch_role,       name='switch_role'),
    path('forgot-password/', views.forgot_password,  name='forgot_password'),
    path('reset-password/', views.reset_password,    name='reset_password'),
]
