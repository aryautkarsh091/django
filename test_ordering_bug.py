"""
Test to reproduce the bug where ordering a parent model crashes
when Meta.ordering contains expressions during multi-table inheritance.
"""
import os
import django

os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'tests.test_sqlite')

# Setup Django
django.setup()

from django.test import TestCase
from tests.ordering.models import Reference, Article, Author
from datetime import datetime


def test_ordering_with_expressions():
    """
    Test that ordering by a foreign key to a model with expressions
    in Meta.ordering doesn't crash.
    """
    print("Creating test data...")

    # Create authors
    author1 = Author.objects.create(name="Author 1")
    author2 = Author.objects.create(name="Author 2")

    # Create articles
    a1 = Article.objects.create(
        headline="Article 1",
        pub_date=datetime(2005, 7, 26),
        author=author1
    )
    a2 = Article.objects.create(
        headline="Article 2",
        pub_date=datetime(2005, 7, 27),
        author=author2
    )

    # Create references - this should trigger the bug
    print("Creating references (this may crash)...")
    try:
        r1 = Reference.objects.create(article=a1)
        r2 = Reference.objects.create(article=a2)

        # Query references - this should order by article which has expressions in ordering
        print("Querying references...")
        refs = list(Reference.objects.all())
        print(f"Success! Got {len(refs)} references")

        # Try to access the query
        print(f"SQL Query: {Reference.objects.all().query}")

    except Exception as e:
        print(f"ERROR: {type(e).__name__}: {e}")
        import traceback
        traceback.print_exc()
        return False

    return True


if __name__ == '__main__':
    success = test_ordering_with_expressions()
    if success:
        print("\n✓ Test passed!")
    else:
        print("\n✗ Test failed!")
