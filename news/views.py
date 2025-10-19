from django.shortcuts import render, get_object_or_404
from django.http import HttpResponseServerError
from .models import Article, Category
from django.shortcuts import redirect
from django.views.decorators.http import require_POST
from django.contrib import messages
from .models import NewsletterSubscriber
from django.core.paginator import Paginator

import logging, traceback, sys

logger = logging.getLogger(__name__)
# if you have models, import them; otherwise keep placeholders
try:
    from .models import Article, Category
except Exception:
    Article = None
    Category = None

def home(request):
    """
    Simple homepage: shows latest articles (if Article model exists),
    otherwise shows welcome placeholder.
    """
    posts = []
    if Article is not None:
        try:
            posts = Article.objects.filter(published=True).order_by('-published_date')[:6]
        except Exception:
            posts = []
    context = {
        'posts': posts,
    }
    return render(request, 'news/home.html', context)


# keep your existing category view — ensure name matches urls.py
def category_news(request, slug):
    """
    Safe category page view.
    - ensures we always return an HttpResponse
    - logs full traceback to console/logger so you can see the root cause
    """
    try:
        category = get_object_or_404(Category, slug=slug)

        # Only show published articles (if you use 'published' boolean)
        posts = Article.objects.filter(category=category)
        # if you have 'published' and 'published_date':
        if 'published' in {f.name for f in Article._meta.get_fields()}:
            posts = posts.filter(published=True)

        posts = posts.order_by('-published_date')

        context = {
            'category': category,
            'posts': posts,
        }

        return render(request, 'news/category.html', context)

    except Exception as exc:
        # log details to console and logger so you can see it in runserver output
        logger.error("Error in category_news view: %s", exc)
        traceback.print_exc(file=sys.stderr)
        # return a helpful page for the browser
        return HttpResponseServerError("Internal server error. Check logs.")
@require_POST
def subscribe(request):
    email = request.POST.get('email', '').strip()
    if not email:
        messages.error(request, "Please enter an email address.")
        return redirect(request.META.get('HTTP_REFERER','/'))

    # create or ignore
    obj, created = NewsletterSubscriber.objects.get_or_create(email=email)
    if created:
        messages.success(request, "Thanks — you are subscribed!")
    else:
        messages.info(request, "You're already subscribed.")
    return redirect(request.META.get('HTTP_REFERER','/'))

def news_detail(request, id):
    # show a single article by id
    article = get_object_or_404(Article, id=id, published=True)
    return render(request, "news/detail.html", {"article": article})