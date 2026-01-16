from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group(required=False)
        group.add_argument('--opt1', type=str, default=None)
        group.add_argument('--opt2', type=str, default=None)

    def handle(self, *args, **options):
        self.stdout.write('opt1=%s,opt2=%s' % (options['opt1'], options['opt2']))
