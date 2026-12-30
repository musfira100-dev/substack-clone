from django.core.exceptions import ValidationError
from django.core.paginator import Paginator
from django.core.validators import validate_email
from django.db.models import Q, F
from django.db.models.functions import Greatest
from django.http import JsonResponse
from django.shortcuts import render, get_object_or_404, redirect
from django.template.loader import render_to_string
from django.views.decorators.http import require_POST

from .models import (Article, Category, Publication, Comment, Podcast, FAQ,
                     Note, Collection, Subscriber)

PAGE_SIZE = 6


def _published():
    return Article.objects.filter(published=True).select_related("publication", "category")


def home(request):
    qs = _published()
    featured = qs.filter(featured=True).first()
    stream = qs.exclude(pk=featured.pk) if featured else qs
    paginator = Paginator(stream, PAGE_SIZE)
    ctx = {
        "featured": featured,
        "articles": paginator.page(1),
        "has_more": paginator.num_pages > 1,
        "watch": Publication.objects.filter(watch_list=True),
        "leaderboard": Publication.objects.filter(leaderboard_rank__isnull=False)[:5],
        "notes": Note.objects.all()[:4],
        "podcasts": Podcast.objects.all()[:4],
        "bestsellers": qs.filter(bestseller=True)[:4],
        "collections": Collection.objects.prefetch_related("publications"),
        "faqs": FAQ.objects.all(),
        "active_category": None,
    }
    return render(request, "blog/home.html", ctx)


def load_more(request):
    try:
        page = max(int(request.GET.get("page", 2)), 1)
    except ValueError:
        page = 2
    cat = request.GET.get("category")
    q = request.GET.get("q", "")
    qs = _published()
    if cat:
        qs = qs.filter(category__slug=cat)
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(subtitle__icontains=q))
    featured = Article.objects.filter(featured=True, published=True).first()
    if featured and not cat and not q:
        qs = qs.exclude(pk=featured.pk)
    paginator = Paginator(qs, PAGE_SIZE)
    if page > paginator.num_pages:
        return JsonResponse({"html": "", "has_more": False})
    html = "".join(render_to_string("blog/_article_row.html", {"a": a}, request=request) for a in paginator.page(page))
    return JsonResponse({"html": html, "has_more": page < paginator.num_pages})


def category(request, slug):
    cat = get_object_or_404(Category, slug=slug)
    qs = _published().filter(category=cat)
    paginator = Paginator(qs, PAGE_SIZE)
    return render(request, "blog/list.html", {
        "title": cat.name, "eyebrow": "Category", "articles": paginator.page(1),
        "has_more": paginator.num_pages > 1, "active_category": cat, "total": qs.count(),
    })


def search(request):
    q = request.GET.get("q", "").strip()
    qs = _published()
    if q:
        qs = qs.filter(Q(title__icontains=q) | Q(subtitle__icontains=q) |
                       Q(content__icontains=q) | Q(publication__name__icontains=q) |
                       Q(publication__author__icontains=q))
    else:
        qs = qs.none()
    paginator = Paginator(qs, PAGE_SIZE)
    return render(request, "blog/list.html", {
        "title": f"Results for “{q}”" if q else "Search", "eyebrow": "Search", "q": q,
        "articles": paginator.page(1), "has_more": paginator.num_pages > 1, "total": qs.count(),
    })


def article_detail(request, slug):
    article = get_object_or_404(Article.objects.select_related("publication", "category"), slug=slug, published=True)
    Article.objects.filter(pk=article.pk).update(views=F("views") + 1)
    if request.method == "POST":
        name = request.POST.get("name", "").strip() or "Anonymous"
        text = request.POST.get("text", "").strip()
        if text:
            Comment.objects.create(article=article, name=name[:80], text=text[:1000])
        return redirect(f"{article.get_absolute_url()}#comments")
    related = _published().filter(category=article.category).exclude(pk=article.pk)[:3]
    if related.count() < 3:
        related = _published().exclude(pk=article.pk)[:3]
    more = _published().filter(publication=article.publication).exclude(pk=article.pk)[:3]
    ctx = {
        "a": article,
        "comments": article.comments.filter(approved=True),
        "related": related,
        "more_from_pub": more,
        "prev_article": _published().filter(published_at__gt=article.published_at).order_by("published_at").first(),
        "next_article": _published().filter(published_at__lt=article.published_at).first(),
    }
    return render(request, "blog/article.html", ctx)


def publication(request, slug):
    pub = get_object_or_404(Publication, slug=slug)
    articles = _published().filter(publication=pub)
    return render(request, "blog/publication.html", {"pub": pub, "articles": articles})


def podcasts(request):
    return render(request, "blog/podcasts.html", {"podcasts": Podcast.objects.all()})


def about(request):
    return render(request, "blog/about.html", {"faqs": FAQ.objects.all()})


@require_POST
def like_article(request, pk):
    a = get_object_or_404(Article, pk=pk)
    liked = request.POST.get("liked") == "1"
    Article.objects.filter(pk=pk).update(likes=Greatest(F("likes") + (1 if liked else -1), 0))
    a.refresh_from_db()
    return JsonResponse({"likes": a.likes})


@require_POST
def like_note(request, pk):
    n = get_object_or_404(Note, pk=pk)
    liked = request.POST.get("liked") == "1"
    Note.objects.filter(pk=pk).update(likes=Greatest(F("likes") + (1 if liked else -1), 0))
    n.refresh_from_db()
    return JsonResponse({"likes": n.likes})


@require_POST
def post_note(request):
    text = request.POST.get("text", "").strip()[:500]
    if not text:
        return JsonResponse({"ok": False}, status=400)
    n = Note.objects.create(author="You", handle="@you", text=text)
    return JsonResponse({"ok": True, "id": n.pk, "text": n.text})


@require_POST
def subscribe(request):
    email = request.POST.get("email", "").strip().lower()
    try:
        validate_email(email)
    except ValidationError:
        return JsonResponse({"ok": False, "msg": "Please enter a valid email."}, status=400)
    pub_id = request.POST.get("pub", "")
    pub = Publication.objects.filter(pk=pub_id).first() if pub_id.isdecimal() else None
    _, created = Subscriber.objects.get_or_create(email=email, defaults={"publication": pub})
    return JsonResponse({"ok": True, "msg": "You're subscribed!" if created else "You're already subscribed."})
