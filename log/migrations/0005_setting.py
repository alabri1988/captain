from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('log', '0004_day_details'),
    ]

    operations = [
        migrations.CreateModel(
            name='Setting',
            fields=[
                ('id', models.BigAutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('key', models.CharField(max_length=100, unique=True)),
                ('value', models.CharField(blank=True, default='', max_length=255)),
            ],
        ),
    ]
