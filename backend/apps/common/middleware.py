class SecurityHeadersMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)

        # La cámara está permitida únicamente dentro del enlace público de firma.
        # El resto del CRM mantiene cámara, micrófono y geolocalización bloqueados.
        public_contract_camera = (
            request.path.startswith("/contratos/firma/")
            and not request.path.endswith("/pdf/")
        )
        camera_policy = "camera=(self)" if public_contract_camera else "camera=()"
        response.setdefault(
            "Permissions-Policy",
            f"{camera_policy}, microphone=(), geolocation=()",
        )
        response.setdefault("Cross-Origin-Opener-Policy", "same-origin")
        response.setdefault("Cross-Origin-Resource-Policy", "same-origin")
        response.setdefault(
            "Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
            "script-src 'self' 'unsafe-inline'; connect-src 'self'; frame-ancestors 'none'; base-uri 'self'; form-action 'self'",
        )
        return response
