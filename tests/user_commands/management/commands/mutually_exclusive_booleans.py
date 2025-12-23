from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument('--flag', action='store_true', dest='flag')
        group.add_argument('--no-flag', action='store_false', dest='flag')

    def handle(self, *args, **options):
        self.stdout.write(f'flag={options["flag"]}')
