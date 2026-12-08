from django.db import migrations, models

def normalize(apps, schema_editor):
    Profile = apps.get_model("users", "User_Registration_Table")
    for label, value in (
        ("Pending Approval", "pending"), ("Approved", "approved"),
        ("Rejected", "rejected"), ("Account Suspended", "suspended"),
    ):
        Profile.objects.using(schema_editor.connection.alias).filter(active_status=label).update(active_status=value)

class Migration(migrations.Migration):
    dependencies = [("users", "0006_alter_user_registration_table_active_status")]
    operations = [
        migrations.RunPython(normalize, migrations.RunPython.noop),
        migrations.AlterField(model_name="user_registration_table", name="active_status",
            field=models.CharField(max_length=16, default="pending", choices=[
                ("pending", "Pending Approval"), ("approved", "Approved"),
                ("rejected", "Rejected"), ("suspended", "Account Suspended"),
            ])),
    ]
