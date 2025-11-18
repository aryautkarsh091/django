from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        # Non-required mutually exclusive group
        group = parser.add_mutually_exclusive_group(required=False)
        group.add_argument('--foo', type=str, dest='foo')
        group.add_argument('--bar', type=str, dest='bar')

    def handle(self, *args, **options):
        if options['foo']:
            self.stdout.write('foo=%s' % options['foo'])
        elif options['bar']:
            self.stdout.write('bar=%s' % options['bar'])
        else:
            self.stdout.write('no options')
