from django.urls import path
from . import views

urlpatterns = [
    path('start/', views.start_game, name='start'),
    path('game/', views.game_view, name='game'),
    path('', views.select_difficulty, name='difficulty_selection')
]