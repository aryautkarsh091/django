from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Test command with mutually exclusive group"

    def add_arguments(self, parser):
        shop = parser.add_mutually_exclusive_group(required=True)
        shop.add_argument('--shop-id', nargs='?', type=int, default=None, dest='shop_id')
        shop.add_argument('--shop', nargs='?', type=str, default=None, dest='shop_name')

    def handle(self, *args, **options):
        if options['shop_id']:
            self.stdout.write(f"shop_id={options['shop_id']}")
        if options['shop_name']:
            self.stdout.write(f"shop_name={options['shop_name']}")
