from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument('--shop-id', nargs='?', type=int, default=None, dest='shop_id')
        group.add_argument('--shop', nargs='?', type=str, default=None, dest='shop_name')

    def handle(self, *args, **options):
        if options['shop_id'] is not None:
            self.stdout.write('shop_id=%s' % options['shop_id'])
        if options['shop_name'] is not None:
            self.stdout.write('shop_name=%s' % options['shop_name'])
