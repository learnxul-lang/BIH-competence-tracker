from django.db import migrations, models
import django.db.models.deletion


class Migration(migrations.Migration):
    dependencies = [("learning", "0006_mastery_study")]
    operations = [
        migrations.CreateModel(name="MasteryStudyAttempt", fields=[
            ("id", models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name="ID")),
            ("question", models.CharField(max_length=40)),
            ("concept", models.CharField(max_length=100)),
            ("prompt", models.TextField()),
            ("expected", models.TextField()),
            ("answer", models.TextField(max_length=1500)),
            ("explanation", models.TextField()),
            ("correct", models.BooleanField()),
            ("delayed", models.BooleanField(default=False)),
            ("next_due", models.DateTimeField()),
            ("created_at", models.DateTimeField(auto_now_add=True)),
            ("record", models.ForeignKey(on_delete=django.db.models.deletion.CASCADE, related_name="attempt_history", to="learning.masterystudyrecord")),
        ], options={"ordering": ["-id"], "indexes": [models.Index(fields=["record", "-id"], name="mastery_history_record_idx")]}),
    ]
