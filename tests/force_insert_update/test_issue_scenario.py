"""
Test that reproduces the exact scenario from the issue description.

In Django 2.2 and earlier, the following commands would result in an INSERT
followed by an UPDATE:

    s0 = Sample.objects.create()
    s1 = Sample(pk=s0.pk, name='Test 1')
    s1.save()

However, in Django 3.0, this resulted in two INSERTs (the second one failing).

This test ensures the fix restores the Django 2.2 behavior.
"""
from uuid import uuid4

from django.db import models
from django.test import TestCase


class Sample(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid4)
    name = models.CharField(blank=True, max_length=100)


class IssueScenarioTests(TestCase):
    def test_issue_scenario_insert_then_update(self):
        """
        Reproduces the exact scenario from the issue.
        Should result in INSERT followed by UPDATE, not two INSERTs.
        """
        # This is the exact code from the issue
        s0 = Sample.objects.create()
        s1 = Sample(pk=s0.pk, name='Test 1')
        s1.save()

        # Verify the behavior
        self.assertEqual(Sample.objects.count(), 1)
        self.assertEqual(Sample.objects.get(pk=s0.pk).name, 'Test 1')

    def test_without_explicit_pk_default_works(self):
        """
        Verify that when pk is NOT explicitly set, the default still works
        and creates new records.
        """
        s1 = Sample(name='First')
        s1.save()

        s2 = Sample(name='Second')
        s2.save()

        # Should have 2 distinct records
        self.assertEqual(Sample.objects.count(), 2)
        self.assertNotEqual(s1.pk, s2.pk)

    def test_behavior_change_with_default_removal(self):
        """
        The issue mentions that removing default=uuid4 from the id field
        changes the behavior. This test documents that different behavior.
        """
        # With a default, creating without pk should work
        s1 = Sample(name='Test')
        s1.save()
        self.assertIsNotNone(s1.pk)

        # If we had a model without a default, we'd need to explicitly set pk
        # (This is just documentation - we can't easily test a model without default here)
