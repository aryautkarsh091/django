from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        # Optional mutually exclusive group (required=False is default)
        group = parser.add_mutually_exclusive_group()
        group.add_argument('--color-id', nargs='?', type=int, default=None, dest='color_id')
        group.add_argument('--color', nargs='?', type=str, default=None, dest='color_name')

    def handle(self, *args, **options):
        if options['color_id']:
            self.stdout.write(f"Color ID: {options['color_id']}")
        elif options['color_name']:
            self.stdout.write(f"Color name: {options['color_name']}")
        else:
            self.stdout.write("No color specified")
