from .models import AuditLog


def request_ip(request):
    forwarded = request.META.get("HTTP_X_FORWARDED_FOR", "")
    return forwarded.split(",")[0].strip() if forwarded else request.META.get("REMOTE_ADDR")


def record(request, action, obj, details=None):
    return AuditLog.objects.create(
        user=request.user if getattr(request, "user", None) and request.user.is_authenticated else None,
        action=action,
        model_name=obj._meta.label_lower,
        object_id=str(obj.pk),
        details=details or {},
        ip_address=request_ip(request),
    )
