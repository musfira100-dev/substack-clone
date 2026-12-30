from django.urls import path
from . import views

app_name = "blog"
urlpatterns = [
    path("", views.home, name="home"),
    path("search/", views.search, name="search"),
    path("category/<slug:slug>/", views.category, name="category"),
    path("article/<slug:slug>/", views.article_detail, name="article"),
    path("publication/<slug:slug>/", views.publication, name="publication"),
    path("podcasts/", views.podcasts, name="podcasts"),
    path("about/", views.about, name="about"),
    path("api/like/<int:pk>/", views.like_article, name="like"),
    path("api/note-like/<int:pk>/", views.like_note, name="note_like"),
    path("api/note/", views.post_note, name="post_note"),
    path("api/subscribe/", views.subscribe, name="subscribe"),
    path("api/load-more/", views.load_more, name="load_more"),
]
