from django.contrib import admin
from django.utils.html import format_html
from .models import (SiteSetting, Category, Publication, Article, Comment,
                     Podcast, FAQ, Note, Collection, Subscriber)


@admin.register(SiteSetting)
class SiteSettingAdmin(admin.ModelAdmin):
    def has_add_permission(self, request):
        return not SiteSetting.objects.exists()

    def has_delete_permission(self, request, obj=None):
        return False


@admin.register(Category)
class CategoryAdmin(admin.ModelAdmin):
    list_display = ("name", "slug", "order", "article_count")
    list_editable = ("order",)
    prepopulated_fields = {"slug": ("name",)}

    @admin.display(description="Articles")
    def article_count(self, obj):
        return obj.articles.count()


@admin.register(Publication)
class PublicationAdmin(admin.ModelAdmin):
    list_display = ("name", "author", "topic", "subscribers_label", "leaderboard_rank", "watch_list", "verified")
    list_editable = ("leaderboard_rank", "watch_list", "verified")
    search_fields = ("name", "author")
    prepopulated_fields = {"slug": ("name",)}


class CommentInline(admin.TabularInline):
    model = Comment
    extra = 0


@admin.register(Article)
class ArticleAdmin(admin.ModelAdmin):
    list_display = ("thumb", "title", "publication", "category", "tier", "featured", "bestseller", "published", "views", "published_at")
    list_display_links = ("thumb", "title")
    list_editable = ("featured", "bestseller", "published")
    list_filter = ("category", "tier", "featured", "bestseller", "published", "publication")
    search_fields = ("title", "subtitle", "content")
    prepopulated_fields = {"slug": ("title",)}
    date_hierarchy = "published_at"
    readonly_fields = ("views", "published_at", "updated_at")
    inlines = [CommentInline]
    actions = ["make_featured", "publish", "unpublish"]
    fieldsets = (
        ("Main content", {"fields": ("title", "slug", "subtitle", "excerpt", "content")}),
        ("Classification", {"fields": ("category", "publication", "tier", "read_time")}),
        ("Cover / look", {"fields": ("cover_image", "cover_gradient", "accent_color")}),
        ("Audio", {"fields": ("has_audio", "audio_duration", "audio_file"), "classes": ("collapse",)}),
        ("Display & stats", {"fields": ("featured", "bestseller", "published", "likes", "restacks", "views", "published_at", "updated_at")}),
    )

    @admin.display(description="Cover")
    def thumb(self, obj):
        return format_html('<div style="width:56px;height:38px;border-radius:6px;{}"></div>', obj.cover_style)

    @admin.action(description="Mark selected as Editor's pick")
    def make_featured(self, request, qs):
        Article.objects.update(featured=False)
        qs.update(featured=True)

    @admin.action(description="Publish selected")
    def publish(self, request, qs):
        qs.update(published=True)

    @admin.action(description="Unpublish selected")
    def unpublish(self, request, qs):
        qs.update(published=False)


@admin.register(Comment)
class CommentAdmin(admin.ModelAdmin):
    list_display = ("name", "article", "approved", "created_at")
    list_editable = ("approved",)
    list_filter = ("approved",)
    search_fields = ("name", "text")


@admin.register(Podcast)
class PodcastAdmin(admin.ModelAdmin):
    list_display = ("title", "show", "host", "duration", "badge")


@admin.register(FAQ)
class FAQAdmin(admin.ModelAdmin):
    list_display = ("question", "order")
    list_editable = ("order",)


@admin.register(Note)
class NoteAdmin(admin.ModelAdmin):
    list_display = ("author", "handle", "text", "likes", "created_at")


@admin.register(Collection)
class CollectionAdmin(admin.ModelAdmin):
    list_display = ("topic", "badge", "order")
    list_editable = ("order",)
    filter_horizontal = ("publications",)


@admin.register(Subscriber)
class SubscriberAdmin(admin.ModelAdmin):
    list_display = ("email", "publication", "created_at")
    search_fields = ("email",)
