from django.contrib.auth.models import User
from django.db import models


class FieldDescriptor:
    """
    A descriptor that mimics the behavior of django-positions' PositionField.
    When accessed on the model class (not instance), it raises AttributeError,
    which causes hasattr(model, field_name) to return False.
    """
    def __init__(self, field):
        self.field = field

    def __get__(self, instance, owner=None):
        if instance is None:
            # When accessed on the model class (not instance), raise an exception
            # This mimics the behavior of PositionField
            raise AttributeError("This descriptor only works on instances")
        return instance.__dict__.get(self.field.name, self.field.default)

    def __set__(self, instance, value):
        instance.__dict__[self.field.name] = value


class DescriptorField(models.IntegerField):
    """
    A field that uses a descriptor which raises AttributeError when accessed
    on the model class, mimicking django-positions' PositionField behavior.
    """
    def contribute_to_class(self, cls, name, private_only=False):
        super().contribute_to_class(cls, name, private_only)
        setattr(cls, name, FieldDescriptor(self))


class Band(models.Model):
    name = models.CharField(max_length=100)
    bio = models.TextField()
    sign_date = models.DateField()

    class Meta:
        ordering = ('name',)

    def __str__(self):
        return self.name


class Song(models.Model):
    name = models.CharField(max_length=100)
    band = models.ForeignKey(Band, models.CASCADE)
    featuring = models.ManyToManyField(Band, related_name='featured')

    def __str__(self):
        return self.name


class Concert(models.Model):
    main_band = models.ForeignKey(Band, models.CASCADE, related_name='main_concerts')
    opening_band = models.ForeignKey(Band, models.CASCADE, related_name='opening_concerts', blank=True)
    day = models.CharField(max_length=3, choices=((1, 'Fri'), (2, 'Sat')))
    transport = models.CharField(max_length=100, choices=(
        (1, 'Plane'),
        (2, 'Train'),
        (3, 'Bus')
    ), blank=True)


class ValidationTestModel(models.Model):
    name = models.CharField(max_length=100)
    slug = models.SlugField()
    users = models.ManyToManyField(User)
    state = models.CharField(max_length=2, choices=(("CO", "Colorado"), ("WA", "Washington")))
    is_active = models.BooleanField(default=False)
    pub_date = models.DateTimeField()
    band = models.ForeignKey(Band, models.CASCADE)
    best_friend = models.OneToOneField(User, models.CASCADE, related_name='best_friend')
    # This field is intentionally 2 characters long (#16080).
    no = models.IntegerField(verbose_name="Number", blank=True, null=True)

    def decade_published_in(self):
        return self.pub_date.strftime('%Y')[:3] + "0's"


class ValidationTestInlineModel(models.Model):
    parent = models.ForeignKey(ValidationTestModel, models.CASCADE)


class DescriptorModel(models.Model):
    """
    A model with a descriptor field to test the fix for ticket #30426.
    The descriptor_field raises AttributeError when accessed on the class,
    which mimics the behavior of django-positions' PositionField.
    """
    name = models.CharField(max_length=100)
    descriptor_field = DescriptorField(default=0)
