from django.core.management.base import BaseCommand


class Command(BaseCommand):
    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument('--shop-id', nargs='?', type=int, default=None, dest='shop_id')
        group.add_argument('--shop', nargs='?', type=str, default=None, dest='shop_name')

    def handle(self, *args, **options):
        if options['shop_id']:
            self.stdout.write('Shop ID: %s' % options['shop_id'])
        elif options['shop_name']:
            self.stdout.write('Shop Name: %s' % options['shop_name'])
        else:
            self.stdout.write('No shop specified')
