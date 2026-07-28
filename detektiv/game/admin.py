from django.contrib import admin
from .models import GameResult
 
@admin.register(GameResult)
class GameResultAdmin(admin.ModelAdmin):
    list_display = ('created_at', 'difficulty', 'caught', 'questions_asked', 'question_limit')
    list_filter = ('difficulty', 'caught')
    ordering = ('-created_at',)