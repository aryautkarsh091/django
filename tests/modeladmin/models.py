from django.contrib.auth.models import User
from django.db import models


class PositionDescriptor:
    """
    Simulates django-positions PositionField descriptor that raises
    an exception when accessed on the model class rather than instance.
    This is used to test that fields accessible only via instance don't
    trigger admin.E108.
    """
    def __init__(self, field):
        self.field = field

    def __get__(self, instance, owner):
        if instance is None:
            # Simulate PositionField behavior: raise exception on class access
            raise AttributeError("This field is only accessible via an instance")
        return instance.__dict__.get(self.field.name)

    def __set__(self, instance, value):
        instance.__dict__[self.field.name] = value


class PositionField(models.IntegerField):
    """
    Simulates django-positions PositionField.
    When accessed on the model class, it raises AttributeError,
    but it's still a valid field that exists in model._meta.
    """
    def contribute_to_class(self, cls, name, **kwargs):
        super().contribute_to_class(cls, name, **kwargs)
        setattr(cls, name, PositionDescriptor(self))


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


class PositionFieldModel(models.Model):
    """
    Model with a PositionField-like field to test that fields
    accessible only via instance don't trigger admin.E108.
    """
    name = models.CharField(max_length=100)
    order = PositionField()


class NoneDescriptor:
    """
    Descriptor that returns None when accessed on the model class.
    Used to test that the fix for #28490 is preserved.
    """
    def __get__(self, instance, owner):
        return None


class DescriptorReturningNoneModel(models.Model):
    """
    Model with a descriptor that returns None to test that
    None-returning descriptors don't incorrectly validate.
    This is the fix for #28490.
    """
    name = models.CharField(max_length=100)
    none_field = NoneDescriptor()


class ManyToManyDescriptorModel(models.Model):
    """
    Model with a M2M field that uses a descriptor raising AttributeError
    to test that E109 is still raised even when hasattr returns False.
    """
    name = models.CharField(max_length=100)
    # Normal M2M field that's accessible via _meta but not via getattr
    # if we wrap it with a descriptor
    users = models.ManyToManyField(User)
