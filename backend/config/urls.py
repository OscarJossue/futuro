from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path
from apps.common.views import health

admin.site.site_header = "Navegare D Tech · Administración"
admin.site.site_title = "Navegare D Tech"
admin.site.index_title = "Administración del CRM"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("salud/", health, name="health"),
    path("", include("apps.accounts.urls")),
    path("", include("apps.dashboard.urls")),
    path("configuracion/", include("apps.company.urls")),
    path("clientes/", include("apps.clients.urls")),
    path("contratos/", include("apps.contracts.urls")),
    path("instalaciones/", include("apps.installations.urls")),
]

# Solo el contenido multimedia público (por ejemplo, el logo de la empresa).
# Los documentos de identidad usan PRIVATE_MEDIA_ROOT y nunca se exponen aquí.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
