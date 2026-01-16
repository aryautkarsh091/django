import django
from django.conf import settings

settings.configure(
    DEBUG=True,
    DATABASES={'default': {'ENGINE': 'django.db.backends.sqlite3', 'NAME': ':memory:'}},
    INSTALLED_APPS=['django.contrib.contenttypes', 'django.contrib.auth', 'django.contrib.admin', 'admin_inlines'],
    SECRET_KEY='test',
    ROOT_URLCONF='admin_inlines.urls',
)
django.setup()

from django.core.management import call_command
call_command('migrate', '--run-syncdb', verbosity=0)

from admin_inlines.models import Author, Book
from django.contrib.auth.models import User, Permission
from django.contrib.contenttypes.models import ContentType
from django.test import RequestFactory

# Create user with view permission
user = User.objects.create_user('test', password='test')
book_ct = ContentType.objects.get_for_model(Book)
view_perm = Permission.objects.get(codename='view_book', content_type=book_ct)
user.user_permissions.add(view_perm)

# Create test data
author = Author.objects.create(name='Test')
book = author.books.create(name='Book')

# Get inline
from admin_inlines.admin import site
report_admin = site._registry[Author]

factory = RequestFactory()
request = factory.get('/')
request.user = user

inline_instances = report_admin.get_inline_instances(request, author)
print(f'Inline instances: {len(inline_instances)}')

if inline_instances:
    inline = inline_instances[0]
    print(f'Inline model: {inline.model}')
    print(f'opts.auto_created: {inline.opts.auto_created}')
    print(f'has_view_permission: {inline.has_view_permission(request, author)}')
    print(f'has_add_permission: {inline.has_add_permission(request, author)}')
    print(f'has_change_permission: {inline.has_change_permission(request, author)}')
    print(f'has_delete_permission: {inline.has_delete_permission(request, author)}')
    print(f'max_num: {inline.max_num}')
