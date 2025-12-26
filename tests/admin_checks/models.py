"""
Tests of ModelAdmin system checks logic.
"""

from django.contrib.contenttypes.fields import GenericForeignKey
from django.contrib.contenttypes.models import ContentType
from django.db import models


class Album(models.Model):
    title = models.CharField(max_length=150)


class Song(models.Model):
    title = models.CharField(max_length=150)
    album = models.ForeignKey(Album, models.CASCADE)
    original_release = models.DateField(editable=False)

    class Meta:
        ordering = ('title',)

    def __str__(self):
        return self.title

    def readonly_method_on_model(self):
        # does nothing
        pass


class TwoAlbumFKAndAnE(models.Model):
    album1 = models.ForeignKey(Album, models.CASCADE, related_name="album1_set")
    album2 = models.ForeignKey(Album, models.CASCADE, related_name="album2_set")
    e = models.CharField(max_length=1)


class Author(models.Model):
    name = models.CharField(max_length=100)


class Book(models.Model):
    name = models.CharField(max_length=100)
    subtitle = models.CharField(max_length=100)
    price = models.FloatField()
    authors = models.ManyToManyField(Author, through='AuthorsBooks')


class AuthorsBooks(models.Model):
    author = models.ForeignKey(Author, models.CASCADE)
    book = models.ForeignKey(Book, models.CASCADE)
    featured = models.BooleanField()


class State(models.Model):
    name = models.CharField(max_length=15)


class City(models.Model):
    state = models.ForeignKey(State, models.CASCADE)


class Influence(models.Model):
    name = models.TextField()

    content_type = models.ForeignKey(ContentType, models.CASCADE)
    object_id = models.PositiveIntegerField()
    content_object = GenericForeignKey('content_type', 'object_id')


class PositionFieldDescriptor:
    """
    A descriptor that simulates django-positions PositionField behavior.
    It raises AttributeError when accessed on the class (not an instance).
    """
    def __init__(self, field):
        self.field = field

    def __get__(self, instance, owner=None):
        if instance is None:
            # Accessed on the model class, not an instance - raise AttributeError
            # This simulates the behavior of PositionField
            raise AttributeError(
                "Field '%s' is only accessible via an instance." % self.field.name
            )
        return instance.__dict__.get(self.field.name, 0)

    def __set__(self, instance, value):
        instance.__dict__[self.field.name] = value


class PositionField(models.IntegerField):
    """
    A custom field that simulates django-positions PositionField.
    It uses a descriptor that raises AttributeError when accessed on the class.
    """
    def contribute_to_class(self, cls, name, **kwargs):
        super().contribute_to_class(cls, name, **kwargs)
        # Replace the default descriptor with our custom one
        setattr(cls, name, PositionFieldDescriptor(self))


class DescriptorModel(models.Model):
    """
    Model with a PositionField-like descriptor that raises AttributeError
    when accessed on the class.
    """
    title = models.CharField(max_length=100)
    order = PositionField()

    class Meta:
        app_label = 'admin_checks'
