from django.urls import path
from . import views

app_name = "installations"
urlpatterns = [
    path("", views.installation_list, name="list"),
    path("nueva/", views.installation_create, name="create"),
    path("<int:pk>/", views.installation_detail, name="detail"),
    path("<int:pk>/editar/", views.installation_update, name="update"),
    path("<int:pk>/recordatorio/", views.installation_remind, name="remind"),
    path("tecnicos/", views.technician_list, name="technicians"),
    path("tecnicos/nuevo/", views.technician_create, name="technician_create"),
    path("tecnicos/<int:pk>/editar/", views.technician_update, name="technician_update"),
]
