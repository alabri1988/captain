from django.db import migrations, models

class Migration(migrations.Migration):
    initial = True
    operations = [migrations.CreateModel(name="Day", fields=[
        ("date", models.DateField(primary_key=True, serialize=False)),
        ("hours", models.FloatField()),
        ("orders", models.PositiveIntegerField()),
        ("bonus", models.FloatField(default=0)),
        ("extra", models.FloatField(default=0)),
    ])]
