from django.urls import path
from . import views

urlpatterns = [
    # Dashboards & Auth
    path('', views.dashboard, name='dashboard'),
    path('login/', views.login_view, name='login'),
    path('register/', views.register_view, name='register'),
    path('logout/', views.logout_view, name='logout'),

    # Reagents Inventory CRUD
    path('reagents/', views.reagent_list, name='reagent_list'),
    path('reagents/add/', views.reagent_create, name='reagent_create'),
    path('reagents/<int:pk>/edit/', views.reagent_edit, name='reagent_edit'),
    path('reagents/<int:pk>/delete/', views.reagent_delete, name='reagent_delete'),

    # Quality Control Test Logs CRUD
    path('tests/', views.test_list, name='test_list'),
    path('tests/add/', views.test_create, name='test_create'),
    path('tests/<int:pk>/', views.test_detail, name='test_detail'),
    path('tests/<int:pk>/edit/', views.test_edit, name='test_edit'),
    path('tests/<int:pk>/review/', views.test_review, name='test_review'),
    path('tests/<int:pk>/pdf/', views.export_coa_pdf, name='export_coa_pdf'),
]
