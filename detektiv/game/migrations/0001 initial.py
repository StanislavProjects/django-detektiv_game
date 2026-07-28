from django.db import migrations, models


class Migration(migrations.Migration):

    initial = True

    dependencies = [
    ]

    operations = [
        migrations.CreateModel(
            name='GameResult',
            fields=[
                ('id', models.AutoField(auto_created=True, primary_key=True, serialize=False, verbose_name='ID')),
                ('difficulty', models.CharField(choices=[('easy', 'Легкий'), ('medium', 'Средний'), ('hard', 'Сложный')], max_length=10, verbose_name='Сложность')),
                ('question_limit', models.PositiveSmallIntegerField(verbose_name='Лимит вопросов')),
                ('questions_asked', models.PositiveSmallIntegerField(verbose_name='Задано вопросов')),
                ('caught', models.BooleanField(default=False, verbose_name='Преступник раскрыт')),
                ('created_at', models.DateTimeField(auto_now_add=True, verbose_name='Дата допроса')),
            ],
            options={
                'verbose_name': 'Результат игры',
                'verbose_name_plural': 'Результаты игр',
                'ordering': ['-created_at'],
            },
        ),
    ]