from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        # Non-required mutually exclusive group
        group = parser.add_mutually_exclusive_group(required=False)
        group.add_argument('--format-json', action='store_true', dest='json_format')
        group.add_argument('--format-xml', action='store_true', dest='xml_format')

    def handle(self, *args, **options):
        if options['json_format']:
            self.stdout.write("format=json")
        elif options['xml_format']:
            self.stdout.write("format=xml")
        else:
            self.stdout.write("format=default")
