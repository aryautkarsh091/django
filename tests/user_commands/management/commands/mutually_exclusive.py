from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        # Required mutually exclusive group
        shop = parser.add_mutually_exclusive_group(required=True)
        shop.add_argument('--shop-id', nargs='?', type=int, default=None, dest='shop_id')
        shop.add_argument('--shop', nargs='?', type=str, default=None, dest='shop_name')

        # Optional mutually exclusive group for testing
        optional_group = parser.add_mutually_exclusive_group(required=False)
        optional_group.add_argument('--mode-a', dest='mode', action='store_const', const='a')
        optional_group.add_argument('--mode-b', dest='mode', action='store_const', const='b')

    def handle(self, *args, **options):
        if options['shop_id']:
            self.stdout.write(f"shop_id={options['shop_id']}")
        if options['shop_name']:
            self.stdout.write(f"shop_name={options['shop_name']}")
        if options.get('mode'):
            self.stdout.write(f"mode={options['mode']}")
