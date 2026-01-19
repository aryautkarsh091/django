from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        # Create a required mutually exclusive group
        shop = parser.add_mutually_exclusive_group(required=True)
        shop.add_argument('--shop-id', nargs='?', type=int, default=None, dest='shop_id')
        shop.add_argument('--shop', nargs='?', type=str, default=None, dest='shop_name')

        # Add another non-required mutually exclusive group
        output = parser.add_mutually_exclusive_group(required=False)
        output.add_argument('--json', action='store_true', dest='output_json')
        output.add_argument('--xml', action='store_true', dest='output_xml')

    def handle(self, *args, **options):
        if options['shop_id']:
            self.stdout.write(f'shop_id={options["shop_id"]}')
        if options['shop_name']:
            self.stdout.write(f'shop_name={options["shop_name"]}')
        if options.get('output_json'):
            self.stdout.write('output=json')
        if options.get('output_xml'):
            self.stdout.write('output=xml')
