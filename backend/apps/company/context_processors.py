from .models import CompanyProfile


def company_context(request):
    try:
        company = CompanyProfile.load()
    except Exception:
        company = None
    return {"company": company}
