from django.core.management.base import BaseCommand


class Command(BaseCommand):
    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument('--shop-id', type=int, dest='shop_id')
        group.add_argument('--shop', type=str, dest='shop_name')

    def handle(self, *args, **options):
        if options.get('shop_id'):
            self.stdout.write(f"Shop ID: {options['shop_id']}")
        if options.get('shop_name'):
            self.stdout.write(f"Shop Name: {options['shop_name']}")
