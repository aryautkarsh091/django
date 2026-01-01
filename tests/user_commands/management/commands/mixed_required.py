from django.core.management.base import BaseCommand


class Command(BaseCommand):
    help = "Test command with both required args and required mutually exclusive group"

    def add_arguments(self, parser):
        # Regular required argument
        parser.add_argument('--required-arg', required=True)

        # Required mutually exclusive group
        group = parser.add_mutually_exclusive_group(required=True)
        group.add_argument('--option-a', dest='option_a')
        group.add_argument('--option-b', dest='option_b')

    def handle(self, *args, **options):
        self.stdout.write(f"required_arg: {options['required_arg']}")
        if options['option_a']:
            self.stdout.write(f"option_a: {options['option_a']}")
        elif options['option_b']:
            self.stdout.write(f"option_b: {options['option_b']}")
