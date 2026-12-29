from django.urls import path

from . import views

app_name = 'trajets'

urlpatterns = [
    path('', views.liste_trajets, name='liste'),
    path('trajet/<int:pk>/', views.detail_trajet, name='detail'),
    path('trajet/nouveau/', views.creer_trajet, name='nouveau'),
    path('trajet/<int:pk>/modifier/', views.modifier_trajet, name='modifier'),
    path('statistiques/', views.statistiques, name='statistiques'),
    path(
        'reservation/<int:pk>/annuler/',
        views.annuler_reservation,
        name='annuler_reservation',
    ),
    path('mon-espace/', views.mon_espace, name='mon_espace'),
]
