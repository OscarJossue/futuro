from django.urls import path
from . import views

app_name = "company"
urlpatterns = [
    path("empresa/", views.general_settings, name="general"),
    path("correo/", views.email_settings, name="email"),
    path("correo/probar/", views.test_email, name="test_email"),
]
