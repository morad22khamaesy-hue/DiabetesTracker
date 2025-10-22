from django.db import migrations, models
from django.db.models import Count


def dedupe_user_date(apps, schema_editor):
    """
    לפני נעילת ה-UNIQUE, ננקה כפילויות קיימות:
    נשמור את הרשומה המאוחרת ביותר (עפ״י measured_at, ואז id) לכל (user_id, measured_date)
    ונמחק את השאר.
    בנוסף, נוודא שאין measured_date=null במקרה שנשארו כאלה.
    """
    GlucoseLog = apps.get_model("patient", "GlucoseLog")

    # ודא שאין ערכי measured_date ריקים (למקרה שקיימים)
    nulls = GlucoseLog.objects.filter(measured_date__isnull=True)
    for row in nulls.iterator():
        # גזירה מתאריך המדידה
        row.measured_date = row.measured_at.date()
        row.save(update_fields=["measured_date"])

    # איתור צמדים כפולים (user_id, measured_date)
    dups = (
        GlucoseLog.objects.values("user_id", "measured_date")
        .annotate(c=Count("id"))
        .filter(c__gt=1)
    )

    # לכל צמד כפול – השאר את המאוחר ביותר ומחק את השאר
    for d in dups:
        qs = (
            GlucoseLog.objects.filter(
                user_id=d["user_id"], measured_date=d["measured_date"]
            )
            .order_by("-measured_at", "-id")
        )
        keep = qs.first()
        qs.exclude(pk=keep.pk).delete()


class Migration(migrations.Migration):

    dependencies = [
        ("patient", "0003_backfill_measured_date"),
    ]

    operations = [
        migrations.RunPython(dedupe_user_date, migrations.RunPython.noop),
        migrations.AlterField(
            model_name="glucoselog",
            name="measured_date",
            field=models.DateField(null=False),
        ),
        migrations.AddConstraint(
            model_name="glucoselog",
            constraint=models.UniqueConstraint(
                fields=["user", "measured_date"],
                name="uniq_glucoselog_user_per_date",
            ),
        ),
    ]
