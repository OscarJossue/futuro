from django.conf import settings


def language_context(request):
    code = request.session.get('ui_language', settings.LANGUAGE_CODE)
    if code not in {'es', 'en'}:
        code = 'es'
    return {'ui_language': code}
