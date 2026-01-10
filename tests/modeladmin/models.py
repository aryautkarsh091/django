from django.contrib.auth.models import User
from django.db import models


class DescriptorField(models.IntegerField):
    """
    A custom field that uses a descriptor which raises an exception when
    accessed on the model class instead of an instance. This mimics the
    behavior of django-positions' PositionField.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def __get__(self, instance, owner):
        if instance is None:
            # Accessed on the class, not an instance - raise an exception
            # This mimics the behavior that causes hasattr(model, field_name) to return False
            raise AttributeError("DescriptorField can only be accessed via instance")
        return super().__get__(instance, owner)


class DescriptorReturnsNone:
    """
    A descriptor that returns None when accessed on the model class.
    This mimics the behavior referenced in bug #28490.
    """
    def __get__(self, instance, owner):
        return None

    def __set__(self, instance, value):
        pass


class DescriptorReturnsNoneField(models.IntegerField):
    """A field that uses a descriptor returning None."""
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)

    def contribute_to_class(self, cls, name, **kwargs):
        super().contribute_to_class(cls, name, **kwargs)
        # Replace the descriptor with one that returns None
        setattr(cls, name, DescriptorReturnsNone())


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
    # Field that raises AttributeError when accessed on the class
    descriptor_field = DescriptorField(default=0)
    # Field with descriptor that returns None (bug #28490)
    descriptor_none_field = DescriptorReturnsNoneField(default=0)

    def decade_published_in(self):
        return self.pub_date.strftime('%Y')[:3] + "0's"


class ValidationTestInlineModel(models.Model):
    parent = models.ForeignKey(ValidationTestModel, models.CASCADE)


class DescriptorM2MField(models.ManyToManyField):
    """A ManyToManyField that raises AttributeError when accessed on the class."""
    def __get__(self, instance, owner):
        if instance is None:
            raise AttributeError("DescriptorM2MField can only be accessed via instance")
        return super().__get__(instance, owner)


class TestModelWithDescriptorM2M(models.Model):
    """
    A model with a ManyToManyField that uses a descriptor raising AttributeError.
    This tests the edge case where hasattr returns False but the field is
    a ManyToManyField, which should raise E109.
    """
    name = models.CharField(max_length=100)
    # Regular M2M for comparison
    regular_m2m = models.ManyToManyField(User, related_name='test_regular')
    # M2M with descriptor that raises AttributeError
    descriptor_m2m = DescriptorM2MField(User, related_name='test_descriptor')
