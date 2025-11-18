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


class DescriptorField(models.IntegerField):
    """
    A field that mimics django-positions PositionField behavior.
    The descriptor's __get__ method raises an exception when accessed on
    the model class rather than on an instance.
    """
    def contribute_to_class(self, cls, name, **kwargs):
        super().contribute_to_class(cls, name, **kwargs)
        # Replace the standard descriptor with our custom one
        setattr(cls, name, InstanceOnlyDescriptor(self))


class InstanceOnlyDescriptor:
    """Descriptor that can only be accessed via an instance."""
    def __init__(self, field):
        self.field = field

    def __get__(self, instance, owner):
        if instance is None:
            raise AttributeError(f"{self.field.name} is only accessible via instance")
        return instance.__dict__.get(self.field.attname, 0)

    def __set__(self, instance, value):
        instance.__dict__[self.field.attname] = value


class DescriptorFieldModel(models.Model):
    """
    Model to test descriptors that are only accessible via instances.
    This simulates the behavior of django-positions PositionField.
    """
    number = models.IntegerField(default=0)
    order = DescriptorField(default=0)


class DescriptorM2MField(models.ManyToManyField):
    """
    A ManyToManyField that mimics django-positions PositionField behavior
    to test that M2M fields still raise E109 even when only accessible via instance.
    """
    def contribute_to_class(self, cls, name, **kwargs):
        super().contribute_to_class(cls, name, **kwargs)
        # Replace the standard descriptor with our custom one
        setattr(cls, name, InstanceOnlyDescriptor(self))


class DescriptorM2MFieldModel(models.Model):
    """
    Model to test M2M descriptors that are only accessible via instances.
    """
    number = models.IntegerField(default=0)
    users = DescriptorM2MField(User)
