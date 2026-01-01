from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Test command with required mutually exclusive group"

    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument('--shop-id', nargs='?', type=int, default=None, dest='shop_id')
        group.add_argument('--shop', nargs='?', type=str, default=None, dest='shop_name')

    def handle(self, *args, **options):
        if options['shop_id']:
            self.stdout.write(f"shop_id: {options['shop_id']}")
        elif options['shop_name']:
            self.stdout.write(f"shop_name: {options['shop_name']}")
