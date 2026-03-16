from django.core.management.base import BaseCommand
from django.contrib.sites.models import Site


class Command(BaseCommand):
    help = 'Update site domain'

    def handle(self, *args, **options):
        Site.objects.update_or_create(
            id=1,
            defaults={'domain': 'sehatahkim.me', 'name': 'SehaTahkim'}
        )
        self.stdout.write(self.style.SUCCESS('Site updated successfully'))
