from django.db import models

class GameResult(models.Model):

    DIFFICULTY_CHOICES = [
        ('easy', 'Легкий'),
        ('medium', 'Средний'),
        ('hard', 'Сложный'),
    ]

    difficulty = models.CharField(
        max_length=10,
        choices=DIFFICULTY_CHOICES,
        verbose_name='Сложность',
    )
    question_limit = models.PositiveSmallIntegerField(
        verbose_name='Лимит вопросов',
    )
    questions_asked = models.PositiveSmallIntegerField(
        verbose_name='Задано вопросов',
    )
    caught = models.BooleanField(
        default=False,
        verbose_name='Преступник раскрыт',
    )
    created_at = models.DateTimeField(
        auto_now_add=True,
        verbose_name='Дата допроса',
    )

    class Meta:
        ordering = ['-created_at']
        verbose_name = 'Результат игры'
        verbose_name_plural = 'Результаты игр'

    def __str__(self):
        status = 'раскрыт' if self.caught else 'не раскрыт'
        return f'{self.get_difficulty_display()} — {status} ({self.created_at:%d.%m.%Y %H:%M})'