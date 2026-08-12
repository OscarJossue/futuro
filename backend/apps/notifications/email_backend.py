from django.core.mail.backends.smtp import EmailBackend as SMTPEmailBackend

from apps.company.models import EmailConfiguration


class DatabaseSMTPBackend(SMTPEmailBackend):
    """SMTP backend para funciones nativas de Django, incluida recuperación de contraseña."""

    def __init__(self, *args, **kwargs):
        config = EmailConfiguration.load()
        kwargs.setdefault("host", config.host)
        kwargs.setdefault("port", config.port)
        kwargs.setdefault("username", config.username)
        kwargs.setdefault("password", config.get_password() if config.has_password else "")
        kwargs.setdefault("use_tls", config.use_tls)
        kwargs.setdefault("use_ssl", config.use_ssl)
        kwargs.setdefault("timeout", 20)
        super().__init__(*args, **kwargs)
        self.enabled = config.is_enabled

    def send_messages(self, email_messages):
        if not self.enabled:
            return 0
        return super().send_messages(email_messages)
