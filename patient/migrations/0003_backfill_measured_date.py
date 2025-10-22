from django.db import migrations
from django.utils import timezone


def backfill_measured_date(apps, schema_editor):
    GlucoseLog = apps.get_model("patient", "GlucoseLog")
    for row in GlucoseLog.objects.all().iterator():
        if row.measured_at and not getattr(row, "measured_date", None):
            try:
                local_dt = timezone.localtime(row.measured_at)
            except Exception:
                local_dt = row.measured_at
            row.measured_date = local_dt.date()
            row.save(update_fields=["measured_date"])


class Migration(migrations.Migration):

    dependencies = [
        ("patient", "0002_add_measured_date_nullable"),
    ]

    operations = [
        migrations.RunPython(backfill_measured_date, reverse_code=migrations.RunPython.noop),
    ]
