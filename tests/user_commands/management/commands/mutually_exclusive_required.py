from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Test command with required mutually exclusive group"

    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument('--shop-id', type=int, dest='shop_id')
        group.add_argument('--shop-name', type=str, dest='shop_name')

    def handle(self, *args, **options):
        shop_id = options.get('shop_id')
        shop_name = options.get('shop_name')

        if shop_id:
            self.stdout.write(f'shop_id={shop_id}')
        elif shop_name:
            self.stdout.write(f'shop_name={shop_name}')
