from django.db import migrations

class Migration(migrations.Migration):
    dependencies = [
        ("patient", "0002_alter_glucoselog_measured_at_and_more"),
        ("patient", "0004_lock_measured_date_notnull_unique"),
    ]

    operations = [
        # Merge-only migration: no ops. This just resolves the graph.
    ]
