from django import forms
from apps.common.forms import StyledModelForm
from .models import CompanyProfile, EmailConfiguration


class CompanyProfileForm(StyledModelForm):
    class Meta:
        model = CompanyProfile
        exclude = ("created_at", "updated_at")
        widgets = {"default_contract_terms": forms.Textarea(attrs={"rows": 8})}


class EmailConfigurationForm(StyledModelForm):
    password = forms.CharField(
        label="Contraseña SMTP",
        required=False,
        widget=forms.PasswordInput(render_value=False),
        help_text="Déjalo vacío para conservar la contraseña guardada.",
    )

    class Meta:
        model = EmailConfiguration
        exclude = ("password_encrypted", "created_at", "updated_at")

    def clean(self):
        cleaned = super().clean()
        if cleaned.get("use_tls") and cleaned.get("use_ssl"):
            raise forms.ValidationError("Selecciona TLS o SSL, no ambos.")
        if cleaned.get("is_enabled"):
            for field_name, message in (
                ("host", "Ingresa el servidor SMTP."),
                ("port", "Ingresa el puerto SMTP."),
                ("username", "Ingresa el usuario SMTP."),
                ("from_email", "Ingresa el correo remitente."),
            ):
                if not cleaned.get(field_name):
                    self.add_error(field_name, message)
            if not (cleaned.get("password") or self.instance.has_password):
                self.add_error("password", "Ingresa la contraseña SMTP.")
        return cleaned

    def save(self, commit=True):
        obj = super().save(commit=False)
        obj.set_password(self.cleaned_data.get("password", ""))
        if commit:
            obj.save()
        return obj
