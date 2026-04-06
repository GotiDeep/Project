from django.urls import path
from . import views

urlpatterns = [
    path('',                      views.dashboard,         name='admin_dashboard'),
    path('spotlight/',            views.spotlight_list,    name='admin_spotlights'),
    path('spotlight/<int:pk>/approve/', views.spotlight_approve, name='spotlight_approve'),
    path('spotlight/<int:pk>/reject/',  views.spotlight_reject,  name='spotlight_reject'),
    path('categories/',           views.category_requests, name='admin_categories'),
    path('categories/<int:pk>/approve/', views.category_approve, name='category_approve'),
    path('categories/<int:pk>/reject/',  views.category_reject,  name='category_reject'),
    path('reports/',              views.reports_list,      name='admin_reports'),
    path('reports/<int:pk>/resolve/', views.report_resolve, name='report_resolve'),
    path('users/',                views.user_list,         name='admin_users'),
    path('users/<int:pk>/ban/',   views.ban_user,          name='ban_user'),
]
