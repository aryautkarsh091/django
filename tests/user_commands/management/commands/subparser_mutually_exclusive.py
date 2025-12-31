from django.core.management.base import BaseCommand


class Command(BaseCommand):
    def add_arguments(self, parser):
        subparsers = parser.add_subparsers(dest='subcommand', required=True)
        parser_foo = subparsers.add_parser('foo')

        # Add mutually exclusive group to the subparser
        group = parser_foo.add_mutually_exclusive_group(required=True)
        group.add_argument('--option1', dest='option1')
        group.add_argument('--option2', dest='option2')

    def handle(self, *args, **options):
        if options['option1']:
            self.stdout.write('option1=%s' % options['option1'])
        if options['option2']:
            self.stdout.write('option2=%s' % options['option2'])
