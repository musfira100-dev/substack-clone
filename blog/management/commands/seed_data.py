import json
import re
from pathlib import Path

from django.core.management.base import BaseCommand

from blog.models import (Category, Publication, Article, Comment, Podcast, FAQ,
                         Note, Collection, SiteSetting)

TW = {  # tailwind-ish pair -> hex used by original design
    "amber": "#fde68a", "blue": "#bfdbfe", "emerald": "#a7f3d0", "stone": "#e7e5e4",
    "rose": "#fecdd3", "slate": "#e2e8f0", "violet": "#ddd6fe", "sky": "#bae6fd",
    "orange": "#fed7aa", "teal": "#99f6e4", "indigo": "#c7d2fe", "purple": "#e9d5ff",
    "green": "#bbf7d0", "red": "#fecaca", "yellow": "#fef08a", "cyan": "#a5f3fc",
    "pink": "#fbcfe8", "fuchsia": "#f5d0fe", "lime": "#d9f99d", "gray": "#e5e7eb",
}
GR = {
    "amber": "#fef3c7", "orange": "#ffedd5", "stone": "#f5f5f4", "sky": "#e0f2fe", "indigo": "#e0e7ff",
    "slate": "#f1f5f9", "emerald": "#d1fae5", "teal": "#ccfbf1", "rose": "#ffe4e6", "violet": "#ede9fe",
    "purple": "#f3e8ff", "blue": "#dbeafe", "green": "#dcfce7", "red": "#fee2e2", "yellow": "#fef9c3",
    "cyan": "#cffafe", "pink": "#fce7f3", "fuchsia": "#fae8ff", "lime": "#ecfccb", "gray": "#f3f4f6",
}


def gradient(tw):
    names = re.findall(r"(?:from|via|to)-([a-z]+)-\d+", tw or "")
    cols = [GR.get(n, "#f5f5f4") for n in names] or ["#fef3c7", "#ffedd5"]
    return f"linear-gradient(135deg,{','.join(cols)})"


def avatar_color(tw):
    m = re.search(r"bg-([a-z]+)-", tw or "")
    return TW.get(m.group(1), "#fde68a") if m else "#fde68a"


def minutes(s):
    m = re.search(r"\d+", s or "")
    return int(m.group()) if m else 5


class Command(BaseCommand):
    help = "Load demo data (articles, publications, podcasts, FAQs…)."

    def handle(self, *args, **opts):
        data = json.loads((Path(__file__).resolve().parents[2] / "fixtures" / "seed_data.json").read_text(encoding="utf-8"))
        SiteSetting.load()
        for i, name in enumerate(data["CATEGORIES"]):
            if name != "All":
                Category.objects.get_or_create(name=name, defaults={"order": i})
        for extra in ["Politics"]:
            pass

        pubs = {}
        for i, p in enumerate(data["WATCH_PUBLICATIONS"]):
            obj, _ = Publication.objects.update_or_create(name=p["name"], defaults=dict(
                author=p["author"], topic=p["topic"], bio=p["bio"], subscribers_label=p["subs"],
                initials=p["initials"], avatar_color=avatar_color(p["color"]), watch_list=True,
                leaderboard_rank=i + 1 if i < 5 else None))
            pubs[p["name"]] = obj

        for a in data["articles"]:
            pub = pubs.get(a["publication"]) or Publication.objects.get_or_create(
                name=a["publication"], defaults=dict(author=a["author"], initials=a["authorInitials"],
                                                     avatar_color=avatar_color(a["avatarBg"])))[0]
            cat, _ = Category.objects.get_or_create(name=a["category"])
            art, created = Article.objects.get_or_create(title=a["title"], defaults=dict(
                subtitle=a["subtitle"], excerpt=a["excerpt"], content="\n\n".join(a["fullContent"]),
                category=cat, publication=pub, cover_gradient=gradient(a["coverTheme"]),
                accent_color=a["coverAccent"], tier=a["tier"], featured=a["featured"],
                bestseller=a["bestseller"], read_time=minutes(a["readTime"]),
                has_audio=a["hasAudio"], audio_duration=a["audioDuration"],
                likes=a["likes"], restacks=a["restacks"]))
            if created:
                for c in a.get("comments", []):
                    Comment.objects.create(article=art, name=c["author"], text=c["text"])

        for p in data["PODCAST_EPISODES"]:
            Podcast.objects.get_or_create(title=p["title"], defaults=dict(
                show=p["show"], host=p["host"], duration=p["duration"], seconds=p["sec"],
                badge=p["badge"], gradient=gradient(p["bg"])))

        for i, f in enumerate(data["FAQ_ITEMS"]):
            FAQ.objects.get_or_create(question=f["q"], defaults=dict(answer=f["a"], order=i))

        notes = [
            ("Nadia Al-Mansoor", "@nadiawrites", "“A good essay doesn’t tell you what to think; it hands you a sharper lens and lets you look out the window yourself.”", 342),
            ("Marcus Chen", "@mchen", "Just crossed 25,000 subscribers on Silicon & Craft without spending a single dollar on ads. Thank you to everyone who shared last Tuesday’s piece.", 518),
            ("Dr. Kavita Patel", "@kavitascience", "Working on Sunday’s dispatch about deep-sea bioluminescence. Nature solved optical engineering millions of years before fiber optics.", 209),
        ]
        for a, h, t, l in notes:
            Note.objects.get_or_create(text=t, defaults=dict(author=a, handle=h, likes=l))

        cols = [
            ("Literature & Essays", "140+ Publications", "#f43f5e"),
            ("Silicon Valley & AI", "210+ Publications", "#2563eb"),
            ("Global Economics", "95+ Publications", "#059669"),
            ("Independent Journalism", "180+ Publications", "#FF6719"),
        ]
        allpubs = list(Publication.objects.all())
        for i, (t, b, c) in enumerate(cols):
            col, _ = Collection.objects.get_or_create(topic=t, defaults=dict(badge=b, accent_color=c, order=i))
            if not col.publications.exists():
                col.publications.set(allpubs[(i * 2) % len(allpubs):(i * 2) % len(allpubs) + 2] or allpubs[:2])

        self.stdout.write(self.style.SUCCESS("Demo data loaded."))
