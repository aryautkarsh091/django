from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        subparsers = parser.add_subparsers(dest='subcommand', help='sub-command help')

        # Add a subcommand with a required mutually exclusive group
        parser_create = subparsers.add_parser('create', help='create help')
        group = parser_create.add_mutually_exclusive_group(required=True)
        group.add_argument('--id', type=int, dest='item_id')
        group.add_argument('--name', type=str, dest='item_name')

    def handle(self, *args, **options):
        subcommand = options.get('subcommand')
        if subcommand == 'create':
            if options['item_id']:
                self.stdout.write(f"Creating item with ID: {options['item_id']}")
            elif options['item_name']:
                self.stdout.write(f"Creating item with name: {options['item_name']}")
