# news/newsapi_utils.py
import requests
from django.conf import settings
from django.utils.dateparse import parse_datetime
from django.db import transaction
from django.utils.text import slugify

# Defensive import for models (module may raise), adapt if necessary
from .models import Category, Article

# Map API "topic" to category slug in your DB
TOPIC_TO_SLUG = {
    "general": "home",
    "world": "world",
    "business": "business",
    "entertainment": "entertainment",
    "health": "health",
    "science": "science",
    "sports": "sports",
    "technology": "technology",
    # add more mapping if you created extra categories
}

BASE_URL = "https://newsapi.org/v2"

def _get_headers():
    key = getattr(settings, "NEWSAPI_KEY", None)
    if not key:
        return None
    return {"Authorization": key}

def _ensure_category(slug_or_name):
    """
    return Category instance. Attempts slug first, then name. If absent, create.
    """
    if isinstance(slug_or_name, Category):
        return slug_or_name
    if not slug_or_name:
        return None
    slug = slug_or_name
    # convert names like "World" to slug "world"
    if " " in slug_or_name or slug_or_name.lower() != slug_or_name:
        candidate = slugify(slug_or_name)
        if Category.objects.filter(slug=candidate).exists():
            return Category.objects.get(slug=candidate)
    # try slug
    try:
        return Category.objects.get(slug=slug)
    except Category.DoesNotExist:
        # try name
        try:
            return Category.objects.get(name__iexact=slug_or_name)
        except Category.DoesNotExist:
            # create fallback: name from slug
            name = slug_or_name.capitalize()
            cat, _ = Category.objects.get_or_create(name=name, defaults={"slug": slugify(name)})
            return cat

def _article_exists(title):
    # avoid exact title duplicates
    return Article.objects.filter(title__iexact=title).exists()

def _assign_fields_and_create(article_data, category_instance):
    """
    Create an Article row carefully based on available model fields.
    article_data is a dict with keys: title, description, url, urlToImage, publishedAt
    """
    title = article_data.get("title") or article_data.get("headline") or "Untitled"
    if not title:
        return None
    if _article_exists(title):
        return None

    content = article_data.get("content") or article_data.get("description") or ""
    image_url = article_data.get("urlToImage") or article_data.get("image")
    published = article_data.get("publishedAt") or article_data.get("published") or None

    # prepare kwargs according to model fields present
    model_fields = {f.name for f in Article._meta.get_fields()}
    kwargs = {"title": title, "content": content} if "content" in model_fields else {"title": title}
    if "category" in model_fields and category_instance:
        kwargs["category"] = category_instance

    # prefer published_date or published_at or created_at
    if published:
        try:
            dt = parse_datetime(published)
            if dt:
                if "published_date" in model_fields:
                    kwargs["published_date"] = dt
                elif "published_at" in model_fields:
                    kwargs["published_at"] = dt
                elif "created_at" in model_fields:
                    kwargs["created_at"] = dt
        except Exception:
            pass

    # create safely inside transaction
    try:
        with transaction.atomic():
            # try to create with kwargs; if model requires other non-null fields it might fail
            art = Article.objects.create(**kwargs)
            # set image_url or image field if present
            if image_url and "image_url" in model_fields:
                try:
                    art.image_url = image_url
                    art.save(update_fields=["image_url"])
                except Exception:
                    pass
            elif image_url and "image" in model_fields:
                # image field expects uploaded file; we store remote URL in image_url if present
                try:
                    if "image_url" in model_fields:
                        art.image_url = image_url
                        art.save(update_fields=["image_url"])
                except Exception:
                    pass
            return art
    except Exception:
        # fallback: minimal create
        try:
            art = Article.objects.create(title=title, content=content if "content" in model_fields else "")
            return art
        except Exception:
            return None

def fetch_from_newsapi(endpoint="top-headlines", params=None):
    headers = _get_headers()
    if not headers:
        print("No NEWSAPI_KEY configured in settings.")
        return None
    url = f"{BASE_URL}/{endpoint}"
    try:
        r = requests.get(url, headers=headers, params=params or {}, timeout=15)
        r.raise_for_status()
        return r.json()
    except Exception as e:
        print("NewsAPI request error:", e)
        return None

def fetch_and_save_by_topic(topic, country="in", page_size=20):
    """
    Fetch articles for a single topic (NewsAPI: category=topic). If top-headlines returns 0,
    fall back to everything?q=topic to increase results.
    """
    if topic not in TOPIC_TO_SLUG:
        print("Topic not mapped to a category:", topic)
    slug = TOPIC_TO_SLUG.get(topic, topic)
    cat = _ensure_category(slug)

    # 1) Try top-headlines with category + country
    params = {"category": topic, "country": country, "pageSize": page_size}
    data = fetch_from_newsapi("top-headlines", params=params)
    articles = []
    if data and data.get("status") == "ok":
        articles = data.get("articles", [])

    # 2) If none returned, fallback to 'everything' with a q=topic search
    if not articles:
        print(f"No top-headlines for topic={topic}, trying everything?q={topic}")
        params2 = {"q": topic, "pageSize": page_size, "language": "en"}
        data2 = fetch_from_newsapi("everything", params=params2)
        if data2 and data2.get("status") == "ok":
            articles = data2.get("articles", [])

    if not articles:
        print(f"No data for topic {topic}")
        return 0

    created = 0
    for a in articles:
        art = _assign_fields_and_create(a, cat)
        if art:
            created += 1
    print(f"Topic={topic} -> fetched {len(articles)}, created {created}")
    return created

def fetch_all_topics(topics=None, country="in", page_size=20):
    topics = topics or list(TOPIC_TO_SLUG.keys())
    total = 0
    for t in topics:
        try:
            total += fetch_and_save_by_topic(t, country=country, page_size=page_size)
        except Exception as e:
            print("Error fetching topic", t, e)
    print("Finished fetching. total created:", total)
    return total
