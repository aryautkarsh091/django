from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        # Non-required mutually exclusive group
        format_group = parser.add_mutually_exclusive_group(required=False)
        format_group.add_argument('--json', action='store_true', dest='use_json')
        format_group.add_argument('--xml', action='store_true', dest='use_xml')

    def handle(self, *args, **options):
        if options['use_json']:
            self.stdout.write('format=json')
        elif options['use_xml']:
            self.stdout.write('format=xml')
        else:
            self.stdout.write('format=default')
