# apps/talent/urls.py
from django.urls import path
from . import views

urlpatterns = [
    path('',                  views.talent_listing,    name='talent_listing'),
    path('<int:pk>/',         views.talent_detail,     name='talent_detail'),
    path('save/<int:pk>/',    views.save_talent,       name='save_talent'),
    path('request-category/', views.request_category,  name='request_category'),
]
