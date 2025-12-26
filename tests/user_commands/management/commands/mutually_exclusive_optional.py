from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        # Optional mutually exclusive group (required=False)
        group = parser.add_mutually_exclusive_group(required=False)
        group.add_argument('--mode-a', action='store_true', dest='mode_a')
        group.add_argument('--mode-b', action='store_true', dest='mode_b')

    def handle(self, *args, **options):
        if options['mode_a']:
            self.stdout.write('mode_a=True')
        elif options['mode_b']:
            self.stdout.write('mode_b=True')
        else:
            self.stdout.write('no mode specified')
