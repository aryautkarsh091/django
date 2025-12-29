from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        subparsers = parser.add_subparsers(dest='subcommand', required=True)
        foo_parser = subparsers.add_parser('foo')
        group = foo_parser.add_mutually_exclusive_group(required=True)
        group.add_argument('--option-a', dest='option_a', type=int)
        group.add_argument('--option-b', dest='option_b', type=str)

    def handle(self, *args, **options):
        if options['option_a']:
            self.stdout.write('option_a=%s' % options['option_a'])
        elif options['option_b']:
            self.stdout.write('option_b=%s' % options['option_b'])
