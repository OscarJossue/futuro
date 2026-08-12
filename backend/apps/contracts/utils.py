import re

SIGNATURE_PATTERN = re.compile(r"^data:image/png;base64,[A-Za-z0-9+/=\r\n]+$")


def request_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")
