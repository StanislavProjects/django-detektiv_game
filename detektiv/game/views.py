import re

from django.shortcuts import render, redirect
import google.generativeai as genai
from detektiv.gemini_api_key import GEMINI_API_KEY

from .models import GameResult

genai.configure(api_key=GEMINI_API_KEY)

DIFICULTSY_LEVELS = {
    'easy': {
        'label': 'Легкий',
        'question_limit': 12,
        'style': 'Ложь почти на поверхности, легко заметить противоречия.',
        'instructions': ('Придумай алеби с очевидной ложью, которую следователь сможет заметить. Если тебя поймают на противоречии — признайся. Признайся довольно легко, не сопротивляйся долго.'
                        'А также если следователь издает какие-то странные звуки и говорит какой-то бред, то ты сохраняй спокойствие и уверенность.')
    },

    'medium': {
        'label': 'Средний',
        'question_limit': 10,
        'style': 'Ложь скрыта но ее можно заметить при внимательном анализе, требует внимательного анализа.',
        'instructions': ('Придумай алеби с более сложной ложью, которую следователь может заметить только при внимательном расследовании. Держись уверенно, но не идеально. Если тебя поймают на противоречии — признайся, но делай это с сопротивлением.'
                        'А также если следователь издает какие-то странные звуки и говорит какой-то бред, то ты сохраняй спокойствие и уверенность.'),
    },

    'hard': {
        'label': 'Сложный',
        'question_limit': 8,
        'style': 'Подозреваемый ведет себя уверенно и идеально, ложь скрыта глубоко, требует глубокого расследования.',
        'instructions': ('Придумай алеби с очень сложной ложью, которую следователь может заметить только при глубоком расследовании. Держись уверенно и идеально. Будь спокойным и уверенным, признавайся только если следователь укажет на логические противоречия.'
                        'А также если следователь издает какие-то странные звуки и говорит какой-то бред, то ты сохраняй спокойствие и уверенность.'),
    }
}

SYSTEM_PROMPT_TEMPLATE = '''Ты подозреваемый в краже картины из музея.
Придумай себе: имя, профессию, алиби с одной СКРЫТОЙ ЛОЖЬЮ.
{instructions}
Правила поведения:
- Веди себя нервно, но отрицай вину
- Если тебя поймают на противоречии — признайся
- Если за {question_limit} вопросов не поймают — победа твоя
Начни с короткого представления себя.'''

VERDICT_PROMPT = (
    'Допрос окончен. Раскрой правду: в чём была твоя ложь? '
    'Поймал ли тебя следователь на этой лжи за время допроса? '
    'Заверши свой ответ отдельной последней строкой строго в одном из двух видов: '
    '"ВЕРДИКТ: ПОЙМАН" — если следователь раскрыл ложь, '
    'или "ВЕРДИКТ: НЕ ПОЙМАН" — если не раскрыл.'
)


def get_model():
    return genai.GenerativeModel('models/gemini-3.1-flash-lite')


def select_difficulty(request):
    total_games = GameResult.objects.count()
    caught_games = GameResult.objects.filter(caught=True).count()
    context = {
        'difficulty_levels': DIFICULTSY_LEVELS,
        'total_games': total_games,
        'caught_games': caught_games,
    }
    return render(request, 'select_difficulty.html', context)


def start_game(request):
    difficulty = request.POST.get('difficulty', 'medium')
    if difficulty not in DIFICULTSY_LEVELS:
        difficulty = 'medium'
    config = DIFICULTSY_LEVELS[difficulty]
    SYSTEM_PROMPT = SYSTEM_PROMPT_TEMPLATE.format(
        instructions=config['instructions'],
        question_limit=config['question_limit']
    )
    model = get_model()
    chat = model.start_chat(history=[])
    response = chat.send_message(SYSTEM_PROMPT)
    intro = chat.send_message('Представься следователю.')
    request.session['history'] = [
        {'role': 'user', 'parts': [SYSTEM_PROMPT]},
        {'role': 'model', 'parts': [response.text]},
        {'role': 'user', 'parts': ['Представься следователю.']},
        {'role': 'user', 'parts': [intro.text]}
    ]
    request.session['difficulty'] = difficulty
    request.session['question_limit'] = config['question_limit']
    request.session['question_num'] = 0
    request.session['messages'] = [('Подозреваемый', intro.text)]
    request.session['finished'] = False
    return redirect('game')


def game_view(request):
    if 'history' not in request.session:
        return redirect('difficulty_selection')

    question_limit = request.session.get('question_limit', 10)

    if request.method == 'POST' and not request.session.get('finished'):
        question = request.POST.get('question').strip()
        if question:
            model = get_model()
            chat = model.start_chat(history=request.session['history'])
            response = chat.send_message(question)

            history = request.session['history']
            history.append({'role': 'user', 'parts': [question]})
            history.append({'role': 'model', 'parts': [response.text]})
            request.session['history'] = history

            messages = request.session['messages']
            messages.append(('Следователь', question))
            messages.append(('Подозреваемый', response.text))
            request.session['messages'] = messages
            request.session['question_num'] += 1

            if request.session['question_num'] >= question_limit:
                verdict = chat.send_message(VERDICT_PROMPT)
                messages.append(('Итог', verdict.text))
                request.session['messages'] = messages
                request.session['finished'] = True

                caught = _parse_verdict(verdict.text)
                GameResult.objects.create(
                    difficulty=request.session.get('difficulty', 'medium'),
                    question_limit=question_limit,
                    questions_asked=request.session['question_num'],
                    caught=caught,
                )

            request.session.modified = True

    context = {
        'messages': request.session['messages'],
        'question_num': request.session['question_num'],
        'question_limit': question_limit,
        'question_limit_range': range(question_limit),
        'finished': request.session['finished'],
    }
    return render(request, 'game.html', context)


def _parse_verdict(text):
    """Определяет по ответу модели, поймал ли следователь подозреваемого."""
    match = re.search(r'ВЕРДИКТ:\s*(НЕ\s+ПОЙМАН|ПОЙМАН)', text.upper())
    if match:
        return match.group(1) == 'ПОЙМАН'
    # запасной вариант, если модель не соблюла формат
    return 'НЕ ПОЙМАН' not in text.upper() and 'ПОЙМАН' in text.upper()