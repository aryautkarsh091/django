from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        # Create an optional (non-required) mutually exclusive group
        group = parser.add_mutually_exclusive_group(required=False)
        group.add_argument('--opt-a', nargs='?', type=int, default=None, dest='opt_a')
        group.add_argument('--opt-b', nargs='?', type=str, default=None, dest='opt_b')

    def handle(self, *args, **options):
        if options['opt_a']:
            self.stdout.write('opt_a=%s' % options['opt_a'])
        if options['opt_b']:
            self.stdout.write('opt_b=%s' % options['opt_b'])
        if not options['opt_a'] and not options['opt_b']:
            self.stdout.write('no options')
