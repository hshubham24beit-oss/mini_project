# news/management/commands/createcategories.py
from django.core.management.base import BaseCommand
from news.models import Category

DEFAULT_CATEGORIES = [
    "Home",
    "World",
    "Politics",
    "Technology",
    "Entertainment",
    "Sports",
    "Business",
    "Science",
    "Health",
    "Opinion",
]

class Command(BaseCommand):
    help = "Create default categories (idempotent)."

    def handle(self, *args, **options):
        created = 0
        for name in DEFAULT_CATEGORIES:
            obj, was_created = Category.objects.get_or_create(name=name)
            if was_created:
                created += 1
                self.stdout.write(self.style.SUCCESS(f"Created category: {name} (slug: {obj.slug})"))
            else:
                self.stdout.write(f"Exists: {name} (slug: {obj.slug})")
        self.stdout.write(self.style.SUCCESS(f"Done. {created} categories created."))
