# Generated migration for adding marks and attempt_number fields

from django.db import migrations, models


class Migration(migrations.Migration):

    dependencies = [
        ('course', '0018_quizquestion_question_type_alter_lesson_content_type'),
    ]

    operations = [
        migrations.AddField(
            model_name='lessonquizattempt',
            name='marks',
            field=models.FloatField(default=0, help_text='Final marks after applying attempt-based deduction'),
        ),
        migrations.AddField(
            model_name='lessonquizattempt',
            name='attempt_number',
            field=models.PositiveIntegerField(default=1),
        ),
    ]
