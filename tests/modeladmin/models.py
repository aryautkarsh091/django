from django.contrib.auth.models import User
from django.db import models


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


# Descriptor that raises AttributeError when accessed on the class
class InstanceOnlyDescriptor:
    """
    A descriptor that can only be accessed via an instance, not the class.
    This simulates the behavior of fields like django-positions' PositionField.
    """
    def __init__(self, field):
        self.field = field

    def __get__(self, instance, owner):
        if instance is None:
            raise AttributeError("This field is only accessible via an instance")
        return instance.__dict__.get(self.field.name)

    def __set__(self, instance, value):
        instance.__dict__[self.field.name] = value


class NoneReturningDescriptor:
    """
    A descriptor that returns None when accessed on the class.
    This is mentioned in bug #28490.
    """
    def __init__(self, field):
        self.field = field

    def __get__(self, instance, owner):
        if instance is None:
            return None
        return instance.__dict__.get(self.field.name)

    def __set__(self, instance, value):
        instance.__dict__[self.field.name] = value


class FieldWithInstanceOnlyDescriptor(models.IntegerField):
    """
    A field that uses an instance-only descriptor, similar to django-positions.
    """
    def contribute_to_class(self, cls, name):
        super().contribute_to_class(cls, name)
        setattr(cls, name, InstanceOnlyDescriptor(self))


class FieldWithNoneReturningDescriptor(models.IntegerField):
    """
    A field that uses a descriptor that returns None for class access.
    """
    def contribute_to_class(self, cls, name):
        super().contribute_to_class(cls, name)
        setattr(cls, name, NoneReturningDescriptor(self))


class DescriptorModel(models.Model):
    """
    Model with a field that uses an instance-only descriptor.
    """
    normal_field = models.IntegerField(default=0)
    instance_only_field = FieldWithInstanceOnlyDescriptor(default=0)
    none_returning_field = FieldWithNoneReturningDescriptor(default=0)
    m2m_field = models.ManyToManyField(User)
