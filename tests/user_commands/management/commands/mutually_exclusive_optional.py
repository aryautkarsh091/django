from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        # This is an optional mutually exclusive group (not required)
        group = parser.add_mutually_exclusive_group(required=False)
        group.add_argument('--foo', type=str, dest='foo')
        group.add_argument('--bar', type=str, dest='bar')

    def handle(self, *args, **options):
        if options['foo']:
            self.stdout.write(f'foo={options["foo"]}')
        if options['bar']:
            self.stdout.write(f'bar={options["bar"]}')
        if not options['foo'] and not options['bar']:
            self.stdout.write('none')
