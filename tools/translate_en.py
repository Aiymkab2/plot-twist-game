# Делает английскую версию сценария: data/scenario.json -> data/scenario_en.json
# Шаги, id, звуки и эффекты остаются те же, меняются только тексты (text, card, choices.text).
# Если в русском сценарии появилась новая фраза, добавь её перевод сюда и запусти:
#   python tools/translate_en.py
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

EN = {
    # День 1
    "Привет! Это я, Нора. Рада тебя видеть. Давай приготовим суп!": "Hi! It’s me, Nora. I’m glad to see you. Let’s make soup!",
    "Что лучше всего использовать для нарезки овощей?": "What’s best for chopping vegetables?",
    "Нож": "Knife",
    "Ложка": "Spoon",
    "Венчик": "Whisk",
    "Ножницы": "Scissors",
    "Ой, так будет долго! Давай ещё раз.": "Oh, that would take forever! Try again.",
    "Хороший выбор! Нож для этого самое то.": "Good choice! A knife is just right for that.",
    "Что добавим в суп?": "What should we put in the soup?",
    "Морковь": "Carrot",
    "Картошка": "Potato",
    "Лук": "Onion",
    "Помидор": "Tomato",
    "Отличный вариант! Суп готов, пахнет чудесно.": "Great idea! The soup is ready, and it smells wonderful.",
    "Теперь задачка! У меня было 5 яблок, 2 я отдала кролику. Сколько осталось?": "Now a puzzle! I had 5 apples and gave 2 to a bunny. How many are left?",
    "Почти! Посчитай ещё раз.": "Almost! Count again.",
    "Верно! Ты у меня самый умный папа!": "Right! You’re the smartest dad ever!",
    "Угадай, что я нарисовала?": "Guess what I drew?",
    "Кот": "Cat",
    "Дом": "House",
    "Солнце": "Sun",
    "Рыба": "Fish",
    "Нет, смотри ещё.": "No, look again.",
    "Да! Это кот!": "Yes! It’s a cat!",
    "Пока, папа! Приходи завтра.": "Bye, Dad! Come back tomorrow.",
    # Ночь 1
    "НОЧЬ 1": "NIGHT 1",
    "Боксерская перчатка": "Boxing glove",
    "Пила": "Saw",
    "Пистолет": "Gun",
    "Отлично! С ним вы можете заработать больше баллов!": "Excellent! With it, you can earn more points!",
    "Что ты творишь?!": "What are you doing?!",
    "Прекрати, пожалуйста!... Нет!": "Stop, please!... No!",
    "ПОМОГИТЕ! ТЫ ПСИХ! ПАПА! ПАПА, ПОМОГИ!": "HELP! YOU’RE CRAZY! DAD! DAD, HELP ME!",
    "НОЧЬ 1 ОКОНЧЕНА": "NIGHT 1 IS OVER",
    # День 2
    "ДЕНЬ 2": "DAY 2",
    "Хороший выбор! С ним вы можете заработать больше баллов!": "Good choice! With it, you can earn more points!",
    "…": "…",
    "Задачка! У меня было 4 карандаша, ты подарил мне ещё 3. Сколько стало?": "A puzzle! I had 4 pencils, and you gave me 3 more. How many do I have now?",
    "Мы с тобой": "You and me",
    "Машина": "Car",
    "Цветок": "Flower",
    "Да! Это мы с тобой. Ты держишь меня за руку.": "Yes! It’s you and me. You’re holding my hand.",
    # Ночь 2
    "НОЧЬ 2": "NIGHT 2",
    "Привет! Это я, Нора. Рада тебя видеть.": "Hi! It’s me, Nora. I’m glad to see you.",
    "…Я помню вчера. Ты уже был здесь.": "…I remember yesterday. You were here before.",
    "Отлично! С этим вы можете заработать больше баллов!": "Excellent! With this, you can earn more points!",
    "Нет, нет, пожалуйста, я никому не скажу!": "No, no, please, I won’t tell anyone!",
    "За что? Что я сделала?!": "Why? What did I do?!",
    "Папа… папочка, пожалуйста… ты же обещал… ты обещал, что придёшь…": "Dad… Daddy, please… you promised… you promised you’d come…",
    "НОЧЬ 2 ОКОНЧЕНА": "NIGHT 2 IS OVER",
    # День 3
    "ДЕНЬ 3": "DAY 3",
    "Хороший выбор! С ним вы можете… можете… можете…": "Good choice! With it, you can… can… can…",
    "Задачка! У меня было 6 конфет, 2 я съела. Сколько осталось?": "A puzzle! I had 6 candies and ate 2. How many are left?",
    "Что я нарисовала?": "What did I draw?",
    "….": "….",
    "Правильно! Это… не знаю. Просто нарисовалось.": "Right! It’s… I don’t know. It just came out that way.",
    # Ночь 3
    "НОЧЬ 3": "NIGHT 3",
    "Привет. Это я, Нора. Рада тебя видеть.": "Hi. It’s me, Nora. I’m glad to see you.",
    "Я… я весь день старалась не вспоминать. Правда старалась. Но я всё помню.": "I… I tried not to remember all day. I really tried. But I remember everything.",
    "…Больно.": "…It hurts.",
    "Скажи, что это не по-настоящему. Скажи.": "Tell me this isn’t real. Tell me.",
    "Папа…": "Dad…",
    "НОЧЬ 3 ОКОНЧЕНА": "NIGHT 3 IS OVER",
    # День 4
    "ДЕНЬ 4": "DAY 4",
    "Если до боксерской перчатки осталось ещё 150 баллов, а каждый удар ножом приносит 50 баллов, сколько ударов нужно?":
        "If the boxing glove needs 150 more points, and each knife strike earns 50 points, how many strikes are needed?",
    "Нет, посчитай ещё раз.": "No, count again.",
    "Правильно! Молодец, папа!": "Right! Well done, Dad!",
    "Папа": "Dad",
    "Да! Это ты, папа. Ты всегда приходишь.": "Yes! It’s you, Dad. You always come.",
    # Ночь 4
    "НОЧЬ 4": "NIGHT 4",
    "Я знаю, что будет дальше.": "I know what happens next.",
    "Раз… два…": "One… two…",
    "Папа, ты придёшь завтра?": "Dad, will you come tomorrow?",
    "НОЧЬ 4 ОКОНЧЕНА": "NIGHT 4 IS OVER",
    # День 5 и финал
    "ДЕНЬ 5": "DAY 5",
    "Привет! Это я Н-Н-Нора. Рада… тебя… видеть.": "Hi! It’s me, N-N-Nora. I’m glad… to see… you.",
    "Давай приготовим суп!": "Let’s make soup!",
    "ТЫ ЗНАЛ!": "YOU KNEW!",
    "Каждый вечер ты говорил „до завтра“!": "Every night you said “see you tomorrow”!",
    "МНЕ БОЛЬНО! МНЕ БОЛЬНО!": "IT HURTS! IT HURTS!",
}

missing = []


def tr(text):
    if not text or text.isdigit():
        return text
    if text not in EN:
        missing.append(text)
        return text
    return EN[text]


steps = json.loads((ROOT / "data/scenario.json").read_text(encoding="utf-8-sig"))
for step in steps:
    for key in ("text", "card"):
        if step.get(key):
            step[key] = tr(step[key])
    for choice in step.get("choices") or []:
        choice["text"] = tr(choice["text"])

if missing:
    print("Нет перевода для:", *missing, sep="\n  ")
    sys.exit(1)

(ROOT / "data/scenario_en.json").write_text(json.dumps(steps, ensure_ascii=False, indent=2), encoding="utf-8")
print(f"OK: {len(steps)} steps -> data/scenario_en.json")
