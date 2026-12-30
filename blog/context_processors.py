from .models import SiteSetting, Category


def site_context(request):
    try:
        site = SiteSetting.load()
        cats = list(Category.objects.all())
    except Exception:
        site, cats = None, []
    return {"site": site, "nav_categories": cats}
