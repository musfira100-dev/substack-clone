# Substack Clone — Django

## Quick start
```bash
python -m venv venv
venv\Scripts\activate        # Windows   (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
python manage.py migrate
python manage.py seed_data   # demo data (optional)
python manage.py createsuperuser
# local: set DJANGO_DEBUG=1 first (Windows PowerShell: $env:DJANGO_DEBUG="1")
python manage.py runserver
```
- Website: http://127.0.0.1:8000/
- Admin panel: http://127.0.0.1:8000/admin/

## Admin panel se kya kar sakte hain
- **Articles**: title, content, cover image upload, category, publication, Free/Paid, featured (Editor's pick), bestseller, audio
- **Publications** (authors), **Categories**, **Podcasts**, **FAQs**, **Notes**, **Collections**
- **Comments** moderation, **Subscribers** list, **Site settings** (hero text, footer, default theme colour)

## Features
- 4 colour themes (orange / navy / green / purple) + Day/Night toggle (saved in browser)
- Article detail page (click on any story): cover, reading progress, font size, listen, likes, save, share, comments, related posts, next/prev
- Category pages, live search, load-more, podcasts page with mini-player, earnings calculator, FAQ accordion
- Scroll-reveal animations, hover effects, toasts

## Production notes
Set `DEBUG=False`, a new `SECRET_KEY`, `ALLOWED_HOSTS`, run `collectstatic`, and serve `media/` via your web server.
