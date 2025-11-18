from django.db import migrations, models


class Migration(migrations.Migration):
    dependencies = [
        ("migrations", "0001_initial"),
    ]
    operations = [
        migrations.AddField("Author", "age", models.IntegerField(default=0)),
    ]
