from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('course', '0016_lessonquiz_lessonquizattempt_quizquestion_quizchoice_and_more'),
    ]

    operations = [
        migrations.AddField(
            model_name='module',
            name='is_published',
            field=models.BooleanField(default=True),
        ),
        migrations.AddField(
            model_name='lesson',
            name='is_published',
            field=models.BooleanField(default=True),
        ),
    ]
