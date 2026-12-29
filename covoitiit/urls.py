from django.contrib import admin
from django.contrib.auth import views as auth_views
from django.urls import include, path

from trajets import views as trajets_views
from trajets.forms import ConnexionForm

urlpatterns = [
    path('admin/', admin.site.urls),
    path(
        'connexion/',
        auth_views.LoginView.as_view(
            template_name='registration/login.html',
            authentication_form=ConnexionForm,
        ),
        name='login',
    ),
    path('deconnexion/', auth_views.LogoutView.as_view(), name='logout'),
    path('inscription/', trajets_views.inscription, name='inscription'),
    path('', include('trajets.urls')),
]
