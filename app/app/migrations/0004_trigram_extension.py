from django.contrib.postgres.operations import TrigramExtension
from django.db import migrations

class Migration(migrations.Migration):
    dependencies = [
        ('app', '0003_contact_contact_unique_phone_number_created_by'),
    ]

    operations = [
        TrigramExtension(),
    ]