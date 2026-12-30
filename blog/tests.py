from django.test import TestCase

from .models import Article, Category, Publication


class RegressionTests(TestCase):
    def setUp(self):
        pub = Publication.objects.create(name="P", author="A B")
        cat = Category.objects.create(name="C")
        self.article = Article.objects.create(
            title="T", content="one\n\ntwo\n\nSECRET", tier="Paid",
            category=cat, publication=pub)

    def test_paid_article_hides_rest(self):
        r = self.client.get(self.article.get_absolute_url())
        self.assertContains(r, "two")
        self.assertNotContains(r, "SECRET")

    def test_bad_input_does_not_crash(self):
        for page in ("abc", "0", "-1"):
            self.assertEqual(self.client.get("/api/load-more/", {"page": page}).status_code, 200)
        r = self.client.post("/api/subscribe/", {"email": "a@b.com", "pub": "abc"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.post("/api/subscribe/", {"email": "@"}).status_code, 400)

    def test_likes_never_negative(self):
        r = self.client.post(f"/api/like/{self.article.pk}/", {"liked": "0"})
        self.assertEqual(r.json()["likes"], 0)
