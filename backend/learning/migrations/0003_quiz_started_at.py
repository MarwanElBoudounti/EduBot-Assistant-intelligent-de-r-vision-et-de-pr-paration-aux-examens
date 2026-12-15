from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ("learning", "0002_revision_plan"),
    ]

    operations = [
        migrations.AddField(
            model_name="quiz",
            name="started_at",
            field=models.DateTimeField(blank=True, null=True),
        ),
    ]
