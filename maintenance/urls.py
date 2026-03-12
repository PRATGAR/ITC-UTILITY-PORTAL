from django.urls import path
from . import views

urlpatterns = [
    path('login/', views.login_view, name='login'),
    path('logout/', views.logout_view, name='logout'),

    path('dashboard/', views.dashboard, name='dashboard'),
    path('analytics/', views.analytics, name='analytics'),

    path('assets/', views.asset_list, name='asset_list'),
    path('assets/new/', views.asset_create, name='asset_create'),
    path('assets/<int:pk>/', views.asset_detail, name='asset_detail'),
    path('assets/<int:pk>/edit/', views.asset_edit, name='asset_edit'),

    path('templates/', views.template_list, name='template_list'),
    path('templates/new/', views.template_create, name='template_create'),
    path('templates/<int:pk>/', views.template_detail, name='template_detail'),
    path('templates/items/<int:pk>/delete/', views.item_delete, name='item_delete'),

    path('submissions/', views.submission_list, name='submission_list'),
    path('submissions/new/', views.submission_start, name='submission_start'),
    path('submissions/<int:pk>/fill/', views.submission_fill, name='submission_fill'),
    path('submissions/<int:pk>/', views.submission_detail, name='submission_detail'),

    path('export/excel/', views.export_submissions_excel, name='export_excel'),
]
