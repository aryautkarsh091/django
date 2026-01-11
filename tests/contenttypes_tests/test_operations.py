from unittest import mock

from django.apps.registry import apps
from django.conf import settings
from django.contrib.contenttypes import management as contenttypes_management
from django.contrib.contenttypes.models import ContentType
from django.core.management import call_command
from django.db import connection, migrations, models
from django.db.migrations.state import ProjectState
from django.test import TransactionTestCase, override_settings


@override_settings(
    MIGRATION_MODULES=dict(
        settings.MIGRATION_MODULES,
        contenttypes_tests='contenttypes_tests.operations_migrations',
    ),
)
class ContentTypeOperationsTests(TransactionTestCase):
    available_apps = [
        'contenttypes_tests',
        'django.contrib.contenttypes',
    ]
    databases = {'default', 'other'}

    def setUp(self):
        app_config = apps.get_app_config('contenttypes_tests')
        models.signals.post_migrate.connect(self.assertOperationsInjected, sender=app_config)

    def tearDown(self):
        app_config = apps.get_app_config('contenttypes_tests')
        models.signals.post_migrate.disconnect(self.assertOperationsInjected, sender=app_config)

    def assertOperationsInjected(self, plan, **kwargs):
        for migration, _backward in plan:
            operations = iter(migration.operations)
            for operation in operations:
                if isinstance(operation, migrations.RenameModel):
                    next_operation = next(operations)
                    self.assertIsInstance(next_operation, contenttypes_management.RenameContentType)
                    self.assertEqual(next_operation.app_label, migration.app_label)
                    self.assertEqual(next_operation.old_model, operation.old_name_lower)
                    self.assertEqual(next_operation.new_model, operation.new_name_lower)

    def test_existing_content_type_rename(self):
        ContentType.objects.create(app_label='contenttypes_tests', model='foo')
        call_command('migrate', 'contenttypes_tests', database='default', interactive=False, verbosity=0,)
        self.assertFalse(ContentType.objects.filter(app_label='contenttypes_tests', model='foo').exists())
        self.assertTrue(ContentType.objects.filter(app_label='contenttypes_tests', model='renamedfoo').exists())
        call_command('migrate', 'contenttypes_tests', 'zero', database='default', interactive=False, verbosity=0)
        self.assertTrue(ContentType.objects.filter(app_label='contenttypes_tests', model='foo').exists())
        self.assertFalse(ContentType.objects.filter(app_label='contenttypes_tests', model='renamedfoo').exists())

    def test_missing_content_type_rename_ignore(self):
        call_command('migrate', 'contenttypes_tests', database='default', interactive=False, verbosity=0,)
        self.assertFalse(ContentType.objects.filter(app_label='contenttypes_tests', model='foo').exists())
        self.assertTrue(ContentType.objects.filter(app_label='contenttypes_tests', model='renamedfoo').exists())
        call_command('migrate', 'contenttypes_tests', 'zero', database='default', interactive=False, verbosity=0)
        self.assertTrue(ContentType.objects.filter(app_label='contenttypes_tests', model='foo').exists())
        self.assertFalse(ContentType.objects.filter(app_label='contenttypes_tests', model='renamedfoo').exists())

    def test_content_type_rename_conflict(self):
        ContentType.objects.create(app_label='contenttypes_tests', model='foo')
        ContentType.objects.create(app_label='contenttypes_tests', model='renamedfoo')
        call_command('migrate', 'contenttypes_tests', database='default', interactive=False, verbosity=0)
        self.assertTrue(ContentType.objects.filter(app_label='contenttypes_tests', model='foo').exists())
        self.assertTrue(ContentType.objects.filter(app_label='contenttypes_tests', model='renamedfoo').exists())
        call_command('migrate', 'contenttypes_tests', 'zero', database='default', interactive=False, verbosity=0)
        self.assertTrue(ContentType.objects.filter(app_label='contenttypes_tests', model='foo').exists())
        self.assertTrue(ContentType.objects.filter(app_label='contenttypes_tests', model='renamedfoo').exists())

    def test_rename_content_type_uses_specified_database(self):
        """
        RenameContentType operation should save to the database specified by
        schema_editor.connection.alias, not the default database.
        """
        app_label = 'test_app'
        old_model = 'oldmodel'
        new_model = 'newmodel'

        # Create a ContentType instance
        project_state = ProjectState()
        new_state = project_state.clone()

        # Create a mock schema editor with a specific database alias
        class MockSchemaEditor:
            def __init__(self, db_alias):
                self.connection = type('obj', (object,), {'alias': db_alias})()

        schema_editor = MockSchemaEditor('other')

        # Create the ContentType on the 'other' database
        content_type = ContentType.objects.db_manager('other').create(
            app_label=app_label,
            model=old_model
        )

        # Mock the apps to return ContentType model
        mock_apps = mock.MagicMock()
        mock_apps.get_model.return_value = ContentType

        # Create the RenameContentType operation
        operation = contenttypes_management.RenameContentType(
            app_label, old_model, new_model
        )

        # Patch the save method to track which database is used
        original_save = ContentType.save
        save_calls = []

        def tracked_save(self, *args, **kwargs):
            save_calls.append(kwargs.get('using'))
            return original_save(self, *args, **kwargs)

        with mock.patch.object(ContentType, 'save', tracked_save):
            # Execute the rename operation
            operation._rename(mock_apps, schema_editor, old_model, new_model)

        # Verify that save was called with using='other'
        self.assertEqual(len(save_calls), 1, "ContentType.save() should be called once")
        self.assertEqual(save_calls[0], 'other',
                        "ContentType.save() should use the database from schema_editor.connection.alias")

        # Verify the content type was actually renamed on the 'other' database
        content_type.refresh_from_db(using='other')
        self.assertEqual(content_type.model, new_model)

        # Clean up
        content_type.delete(using='other')
