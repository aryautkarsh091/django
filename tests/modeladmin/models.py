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


class InstanceOnlyDescriptor:
    """
    A descriptor that mimics fields accessible only via instance
    (like django-positions' PositionField). Raises AttributeError when
    accessed on the model class rather than an instance.
    """
    def __get__(self, instance, owner=None):
        if instance is None:
            # Accessed on the class, not an instance
            raise AttributeError("This field is only accessible via an instance")
        # Return the actual field value stored in the instance __dict__
        return instance.__dict__.get(self.field_name, self.field.get_default())

    def __set__(self, instance, value):
        instance.__dict__[self.field_name] = value


class PositionField(models.IntegerField):
    """
    Custom field that simulates django-positions PositionField behavior.
    The field's descriptor raises AttributeError when accessed on the model
    class (not instance), which causes hasattr(model, field_name) to return False.
    """
    def contribute_to_class(self, cls, name, **kwargs):
        super().contribute_to_class(cls, name, **kwargs)
        # Replace the field descriptor with one that raises AttributeError on class access
        descriptor = InstanceOnlyDescriptor()
        descriptor.field_name = name
        descriptor.field = self
        setattr(cls, name, descriptor)


class ValidationTestModelWithInstanceOnlyField(models.Model):
    """
    Model to test fields that are accessible only via instance.
    This reproduces the issue with django-positions PositionField.
    """
    name = models.CharField(max_length=100)
    # This simulates a field like PositionField from django-positions
    # hasattr(Model, 'position') returns False, but Model._meta.get_field('position') works
    position = PositionField(default=0)
    users = models.ManyToManyField(User)
