from django.db import migrations, models

class Migration(migrations.Migration):
    dependencies = [("learning", "0003_python_assessment")]
    operations = [migrations.AddField(model_name="pythonexercise", name="language", field=models.CharField(default="python", max_length=20))]
