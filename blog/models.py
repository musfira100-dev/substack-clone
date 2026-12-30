from django.db import models
from django.urls import reverse
from django.utils.text import slugify


class SiteSetting(models.Model):
    """Singleton: homepage hero text, footer text, etc. — editable from admin."""
    site_name = models.CharField(max_length=80, default="Substack")
    hero_badge = models.CharField(max_length=200, default="Over 4 million paid subscriptions across independent media")
    hero_title = models.CharField(max_length=250, default="Where independent writers and thinkers build their home.")
    hero_subtitle = models.TextField(default="Publish newsletters, podcasts, and essays directly to your audience. Own your mailing list, build real community, and get paid without algorithmic gatekeepers.")
    footer_text = models.CharField(max_length=250, default="© 2026 Substack Clone. Built with Django.")
    default_accent = models.CharField(max_length=10, default="orange",
                                      choices=[("orange", "Orange"), ("navy", "Navy"), ("green", "Green"), ("purple", "Purple")])

    class Meta:
        verbose_name = "Site setting"
        verbose_name_plural = "Site settings"

    def __str__(self):
        return "Site settings"

    def save(self, *args, **kwargs):
        self.pk = 1
        super().save(*args, **kwargs)

    @classmethod
    def load(cls):
        obj, _ = cls.objects.get_or_create(pk=1)
        return obj


class Category(models.Model):
    name = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(max_length=70, unique=True, blank=True)
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "name"]
        verbose_name_plural = "categories"

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name.replace("&", "and"))
        super().save(*args, **kwargs)

    def __str__(self):
        return self.name


class Publication(models.Model):
    name = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True, blank=True)
    author = models.CharField(max_length=100)
    topic = models.CharField(max_length=60, blank=True)
    bio = models.CharField(max_length=250, blank=True)
    subscribers_label = models.CharField(max_length=40, blank=True, help_text="e.g. 142K subscribers")
    initials = models.CharField(max_length=3, blank=True)
    avatar = models.ImageField(upload_to="avatars/", blank=True, null=True)
    avatar_color = models.CharField(max_length=20, default="#fde68a", help_text="Background colour for initials badge")
    verified = models.BooleanField(default=True)
    leaderboard_rank = models.PositiveIntegerField(null=True, blank=True, help_text="Show in 'Rising' sidebar")
    watch_list = models.BooleanField(default=False, help_text="Show in 'Publications to watch' carousel")

    class Meta:
        ordering = ["leaderboard_rank", "name"]

    def save(self, *args, **kwargs):
        if not self.slug:
            self.slug = slugify(self.name.replace("&", "and"))
        if not self.initials:
            self.initials = "".join(w[0] for w in self.author.split()[:2]).upper()
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("blog:publication", args=[self.slug])

    def __str__(self):
        return self.name


class Article(models.Model):
    TIER = [("Free", "Free"), ("Paid", "Paid")]
    title = models.CharField(max_length=250)
    slug = models.SlugField(max_length=270, unique=True, blank=True)
    subtitle = models.TextField(blank=True)
    excerpt = models.TextField(blank=True)
    content = models.TextField(help_text="Full article. Separate paragraphs with a blank line. HTML is allowed.")
    category = models.ForeignKey(Category, on_delete=models.PROTECT, related_name="articles")
    publication = models.ForeignKey(Publication, on_delete=models.CASCADE, related_name="articles")
    cover_image = models.ImageField(upload_to="covers/", blank=True, null=True)
    cover_gradient = models.CharField(max_length=120, blank=True,
                                      help_text="Optional CSS gradient used if no cover image, e.g. linear-gradient(135deg,#fde68a,#fff7ed)")
    accent_color = models.CharField(max_length=10, default="#D97706")
    tier = models.CharField(max_length=4, choices=TIER, default="Free")
    featured = models.BooleanField(default=False, help_text="Editor's pick on homepage")
    bestseller = models.BooleanField(default=False)
    read_time = models.PositiveIntegerField(default=5, help_text="Minutes")
    has_audio = models.BooleanField(default=False)
    audio_duration = models.CharField(max_length=10, blank=True)
    audio_file = models.FileField(upload_to="audio/", blank=True, null=True)
    likes = models.PositiveIntegerField(default=0)
    restacks = models.PositiveIntegerField(default=0)
    views = models.PositiveIntegerField(default=0, editable=False)
    published = models.BooleanField(default=True)
    published_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        ordering = ["-published_at"]

    def save(self, *args, **kwargs):
        if not self.slug:
            base = slugify(self.title)[:240] or "article"
            slug, n = base, 2
            while Article.objects.filter(slug=slug).exclude(pk=self.pk).exists():
                slug = f"{base}-{n}"; n += 1
            self.slug = slug
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("blog:article", args=[self.slug])

    @property
    def paragraphs(self):
        return [p.strip() for p in self.content.replace("\r", "").split("\n\n") if p.strip()]

    @property
    def visible_paragraphs(self):
        """Paid articles show only a preview (there is no paid login yet)."""
        return self.paragraphs[:2] if self.tier == "Paid" else self.paragraphs

    @property
    def approved_comment_count(self):
        return self.comments.filter(approved=True).count()

    @property
    def cover_style(self):
        if self.cover_image:
            return f"background-image:url('{self.cover_image.url}');background-size:cover;background-position:center"
        return f"background:{self.cover_gradient or 'linear-gradient(135deg,#fde68a,#fff7ed 60%,#f5f5f4)'}"

    def __str__(self):
        return self.title


class Comment(models.Model):
    article = models.ForeignKey(Article, on_delete=models.CASCADE, related_name="comments")
    name = models.CharField(max_length=80)
    text = models.TextField(max_length=1000)
    approved = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.name} on {self.article}"


class Podcast(models.Model):
    show = models.CharField(max_length=120)
    host = models.CharField(max_length=100)
    title = models.CharField(max_length=250)
    description = models.TextField(blank=True)
    duration = models.CharField(max_length=10, help_text="mm:ss")
    seconds = models.PositiveIntegerField(default=0)
    badge = models.CharField(max_length=40, blank=True)
    gradient = models.CharField(max_length=120, default="linear-gradient(135deg,#fef3c7,#ffedd5)")
    cover_image = models.ImageField(upload_to="podcasts/", blank=True, null=True)
    audio_file = models.FileField(upload_to="podcasts/audio/", blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.show} — {self.title}"


class FAQ(models.Model):
    question = models.CharField(max_length=250)
    answer = models.TextField()
    order = models.PositiveIntegerField(default=0)

    class Meta:
        ordering = ["order", "id"]
        verbose_name = "FAQ"
        verbose_name_plural = "FAQs"

    def __str__(self):
        return self.question


class Note(models.Model):
    author = models.CharField(max_length=100)
    handle = models.CharField(max_length=60, blank=True)
    text = models.TextField(max_length=500)
    likes = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-created_at"]

    def __str__(self):
        return f"{self.author}: {self.text[:40]}"


class Collection(models.Model):
    topic = models.CharField(max_length=100)
    badge = models.CharField(max_length=60, blank=True)
    accent_color = models.CharField(max_length=10, default="#FF6719")
    order = models.PositiveIntegerField(default=0)
    publications = models.ManyToManyField(Publication, blank=True, related_name="collections")

    class Meta:
        ordering = ["order"]

    def __str__(self):
        return self.topic


class Subscriber(models.Model):
    email = models.EmailField(unique=True)
    publication = models.ForeignKey(Publication, on_delete=models.SET_NULL, null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    def __str__(self):
        return self.email
