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


class ProblematicDescriptorField(models.Field):
    """
    A field whose descriptor raises AttributeError when accessed on the model class.
    This is similar to django-positions' PositionField and is used to test
    the fix for #28490 which broke list_display validation for such fields.
    """
    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self._descriptor = None

    def contribute_to_class(self, cls, name, **kwargs):
        super().contribute_to_class(cls, name, **kwargs)
        # Replace the default DeferredAttribute with our problematic descriptor
        class ProblemDescriptor:
            def __get__(descriptor_self, obj, objtype=None):
                if obj is None:
                    raise AttributeError('Cannot access on class')
                return obj.__dict__.get(self.attname, None)
            def __set__(descriptor_self, obj, value):
                obj.__dict__[self.attname] = value
        setattr(cls, self.attname, ProblemDescriptor())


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


class ProblematicModelForListDisplay(models.Model):
    """
    A model with a field that has a descriptor that raises on class access.
    Used to test the fix for #28490 in list_display validation.
    """
    name = models.CharField(max_length=100)
    order = ProblematicDescriptorField()

    class Meta:
        pass  # Will be set by the test


class ValidationTestInlineModel(models.Model):
    parent = models.ForeignKey(ValidationTestModel, models.CASCADE)
