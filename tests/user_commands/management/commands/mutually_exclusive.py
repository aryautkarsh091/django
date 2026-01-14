from django.core.management.base import BaseCommand


class Command(BaseCommand):
    def add_arguments(self, parser):
        # Create a required mutually exclusive group
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument('--shop-id', type=int, dest='shop_id')
        group.add_argument('--shop', type=str, dest='shop_name')

    def handle(self, *args, **options):
        if options['shop_id']:
            self.stdout.write(f"shop_id={options['shop_id']}")
        if options['shop_name']:
            self.stdout.write(f"shop_name={options['shop_name']}")
