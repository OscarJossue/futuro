from django.urls import path
from . import views

app_name = "contracts"
urlpatterns = [
    path("", views.contract_list, name="list"),
    path("nuevo/", views.contract_create, name="create"),
    path("<int:pk>/", views.contract_detail, name="detail"),
    path("<int:pk>/editar/", views.contract_update, name="update"),
    path("<int:pk>/enviar/", views.contract_send, name="send"),
    path("<int:pk>/pdf/", views.contract_pdf, name="pdf"),
    path("<int:pk>/documento/<str:kind>/", views.protected_document, name="document"),
    path("<int:pk>/verificacion-facial/aprobar/", views.approve_facial_review, name="approve_facial_review"),
    path("firma/<uuid:token>/", views.contract_public, name="public"),
    path("firma/<uuid:token>/pdf/", views.contract_public_pdf, name="public_pdf"),
]
