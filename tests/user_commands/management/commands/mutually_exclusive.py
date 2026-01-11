from django.core.management.base import BaseCommand


class Command(BaseCommand):
    def add_arguments(self, parser):
        # Required mutually exclusive group
        shop_group = parser.add_mutually_exclusive_group(required=True)
        shop_group.add_argument('--shop-id', type=int, dest='shop_id')
        shop_group.add_argument('--shop', type=str, dest='shop_name')

        # Optional mutually exclusive group
        format_group = parser.add_mutually_exclusive_group(required=False)
        format_group.add_argument('--json', action='store_true', dest='use_json')
        format_group.add_argument('--xml', action='store_true', dest='use_xml')

    def handle(self, *args, **options):
        shop_id = options.get('shop_id')
        shop_name = options.get('shop_name')
        use_json = options.get('use_json', False)
        use_xml = options.get('use_xml', False)

        if shop_id:
            self.stdout.write(f'shop_id={shop_id}')
        if shop_name:
            self.stdout.write(f'shop_name={shop_name}')
        if use_json:
            self.stdout.write('format=json')
        if use_xml:
            self.stdout.write('format=xml')
