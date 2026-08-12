from apps.common.forms import StyledModelForm
from .models import Client


class ClientForm(StyledModelForm):
    class Meta:
        model = Client
        fields = (
            "first_name", "last_name", "identification", "email", "phone",
            "address", "city", "province", "reference", "notes",
        )
