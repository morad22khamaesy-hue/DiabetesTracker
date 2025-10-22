from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("patient", "0001_initial"),
    ]

    operations = [
        migrations.AddField(
            model_name="glucoselog",
            name="measured_date",
            field=models.DateField(blank=True, null=True, db_index=True, editable=False),
        ),
    ]
