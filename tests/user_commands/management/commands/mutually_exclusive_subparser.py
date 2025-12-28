from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        subparsers = parser.add_subparsers(dest='subcommand')

        # Subparser with mutually exclusive group
        foo_parser = subparsers.add_parser('foo')
        group = foo_parser.add_mutually_exclusive_group(required=True)
        group.add_argument('--option-a', dest='option', action='store_const', const='a')
        group.add_argument('--option-b', dest='option', action='store_const', const='b')

    def handle(self, *args, **options):
        if options['subcommand'] == 'foo':
            self.stdout.write(f"subcommand=foo, option={options['option']}")
