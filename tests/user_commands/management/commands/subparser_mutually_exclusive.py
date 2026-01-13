from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        subparsers = parser.add_subparsers(dest='subcommand')
        subparser = subparsers.add_parser('foo')
        group = subparser.add_mutually_exclusive_group(required=True)
        group.add_argument('--bar', type=int)
        group.add_argument('--baz', type=str)

    def handle(self, *args, **options):
        self.stdout.write('subcommand: %s' % options['subcommand'])
        self.stdout.write('bar: %s' % options.get('bar'))
        self.stdout.write('baz: %s' % options.get('baz'))
