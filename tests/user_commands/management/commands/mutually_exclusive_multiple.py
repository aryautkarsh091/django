from django.core.management.base import BaseCommand


class Command(BaseCommand):

    def add_arguments(self, parser):
        # Test with multiple mutually exclusive groups
        group1 = parser.add_mutually_exclusive_group(required=True)
        group1.add_argument('--foo', dest='foo')
        group1.add_argument('--bar', dest='bar')

        group2 = parser.add_mutually_exclusive_group(required=False)
        group2.add_argument('--baz', dest='baz')
        group2.add_argument('--qux', dest='qux')

    def handle(self, *args, **options):
        if options['foo']:
            self.stdout.write('foo=%s' % options['foo'])
        if options['bar']:
            self.stdout.write('bar=%s' % options['bar'])
        if options['baz']:
            self.stdout.write('baz=%s' % options['baz'])
        if options['qux']:
            self.stdout.write('qux=%s' % options['qux'])
