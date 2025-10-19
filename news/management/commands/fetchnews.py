# news/management/commands/fetchnews.py
from django.core.management.base import BaseCommand
from news.newsapi_utils import fetch_all_topics

class Command(BaseCommand):
    help = "Fetch news from NewsAPI and save into Article model."

    def add_arguments(self, parser):
        parser.add_argument('--country', default='in', help='country code for top-headlines')
        parser.add_argument('--page-size', type=int, default=20, help='pageSize for NewsAPI per topic')
        parser.add_argument('--topics', nargs='*', default=None, help='optional list of topics to fetch')

    def handle(self, *args, **options):
        country = options['country']
        page_size = options['page_size']
        topics = options['topics']
        created = fetch_all_topics(topics=topics, country=country, page_size=page_size)
        self.stdout.write(self.style.SUCCESS(f'Done. Created {created} articles.'))
