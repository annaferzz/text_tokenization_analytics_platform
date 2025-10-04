"""
Модуль для предварительной обработки и очистки русскоязычных новостных текстов
Выполняет:
- Удаление HTML-разметки, служебных символов и рекламных блоков по ключевым фразам
- Стандартизацию пробельных символов
- Приведение к нижнему регистру
- Фильтрацию стоп-слов
"""

import json
import re
from typing import Dict, List
from bs4 import BeautifulSoup
import nltk
from nltk.corpus import stopwords

# Список "стоп-фраз", которые обозначают начало служебного блока в статьях "Ведомостей"
BOILERPLATE_ANCHORS = [
    "Нажимая кнопку «Подписаться»",
    "Любое использование материалов допускается только при соблюдении",
    "Новости, аналитика, прогнозы и другие материалы, представленные на данном сайте",
    "На информационном ресурсе применяются рекомендательные технологии",
    "Все права защищены © АО Бизнес Ньюс Медиа",
    "СМИ2, INFOX, 24smi"
]

# Загрузка стоп-слов для русского языка
try:
    russian_stopwords = set(stopwords.words('russian'))
except LookupError:
    print("Загрузка стоп-слов NLTK...")
    nltk.download('stopwords')
    russian_stopwords = set(stopwords.words('russian'))


def remove_boilerplate(text: str, anchors: list = BOILERPLATE_ANCHORS) -> str:
    """
    Удаляет служебные и рекламные блоки из текста,
    находя первую "стоп-фразу" и обрезая текст до нее.
    """
    for anchor in anchors:
        position = text.lower().find(anchor.lower())
        if position != -1:
            return text[:position].strip()
    return text


def remove_html(text: str) -> str:
    """
    Удаляет HTML-разметку из текста

    Args:
        text: Исходный текст с возможной HTML-разметкой

    Returns:
        Очищенный текст без HTML-тегов
    """
    soup = BeautifulSoup(text, 'html.parser')
    return soup.get_text()


def remove_special_chars(text: str) -> str:
    """
    Удаляет служебные символы и рекламные блоки.

    Args:
        text: Исходный текст.

    Returns:
        Текст без служебных символов.
    """
    # Удаление URL
    text = re.sub(r'http[s]?://(?:[a-zA-Z]|[0-9]|[$-_@.&+]|[!*\\(\\),]|(?:%[0-9a-fA-F][0-9a-fA-F]))+', '', text)

    # Удаление email адресов
    text = re.sub(r'\\S+@\\S+', '', text)

    # Удаление множественных знаков препинания
    text = re.sub(r'[!]{2,}', '!', text)
    text = re.sub(r'[?]{2,}', '?', text)
    text = re.sub(r'[.]{2,}', '.', text)

    # Замена кавычек на пробел для их последующего удаления
    text = text.replace('"', ' ')

    return text


def normalize_whitespace(text: str) -> str:
    """
    Стандартизация пробельных символов

    Args:
        text: Исходный текст

    Returns:
        Текст с нормализованными пробелами
    """
    # Замена табуляции и переносов строк на пробелы
    text = re.sub(r'[\t\n\r\f\v]', ' ', text)

    # Удаление множественных пробелов
    text = re.sub(r' +', ' ', text)

    # Удаление пробелов в начале и конце
    text = text.strip()

    return text


def to_lowercase(text: str) -> str:
    """
    Приведение текста к нижнему регистру

    Args:
        text: Исходный текст

    Returns:
        Текст в нижнем регистре
    """
    return text.lower()


def remove_stopwords(text: str, stopwords_set: set = None) -> str:
    """
    Фильтрация стоп-слов

    Args:
        text: Исходный текст
        stopwords_set: Набор стоп-слов (по умолчанию русские стоп-слова)

    Returns:
        Текст без стоп-слов
    """
    if stopwords_set is None:
        stopwords_set = russian_stopwords

    # Токенизация по словам
    words = text.split()

    # Фильтрация стоп-слов и пунктуации
    filtered_words = [
        word for word in words
        if word and word not in stopwords_set and len(word) > 1
    ]

    return ' '.join(filtered_words)


def clean_text(text: str,
               remove_boilerplate_block: bool = True,
               remove_html_tags: bool = True,
               remove_special: bool = True,
               normalize_spaces: bool = True,
               lowercase: bool = True,
               filter_stopwords: bool = True) -> str:
    """
    Полная очистка и нормализация текста

    Args:
        text: Исходный текст
        remove_html_tags: Удалять ли HTML-разметку
        remove_special: Удалять ли служебные символы
        normalize_spaces: Нормализовать ли пробелы
        lowercase: Приводить ли к нижнему регистру
        filter_stopwords: Фильтровать ли стоп-слова

    Returns:
        Очищенный и нормализованный текст
    """
    if not text or not isinstance(text, str):
        return ""

    # Шаг 1: Удаление служебных/рекламных блоков (самый первый шаг)
    if remove_boilerplate_block:
        text = remove_boilerplate(text)

    # Шаг 1: Удаление HTML-разметки
    if remove_html_tags:
        text = remove_html(text)

    # Шаг 2: Удаление служебных символов
    if remove_special:
        text = remove_special_chars(text)

    # Шаг 3: Стандартизация пробелов
    if normalize_spaces:
        text = normalize_whitespace(text)

    # Шаг 4: Приведение к нижнему регистру
    if lowercase:
        text = to_lowercase(text)

    # Шаг 5: Фильтрация стоп-слов
    if filter_stopwords:
        text = remove_stopwords(text)

    return text


def process_corpus(input_file: str,
                   output_file: str,
                   clean_title: bool = True,
                   clean_text_content: bool = True,
                   **cleaning_params) -> Dict[str, int]:
    """
    Обработка корпуса текстов из JSONL файла

    Args:
        input_file: Путь к входному JSONL файлу
        output_file: Путь к выходному JSONL файлу
        clean_title: Очищать ли заголовки
        clean_text_content: Очищать ли основной текст
        **cleaning_params: Дополнительные параметры для функции clean_text

    Returns:
        Словарь со статистикой обработки
    """
    processed_count = 0
    skipped_count = 0

    with open(input_file, 'r', encoding='utf-8') as infile, \
         open(output_file, 'w', encoding='utf-8') as outfile:

        for line in infile:
            try:
                article = json.loads(line.strip())

                # Очистка заголовка
                if clean_title and 'title' in article:
                    article['title_cleaned'] = clean_text(article['title'], **cleaning_params)

                # Очистка основного текста
                if clean_text_content and 'text' in article:
                    article['text_cleaned'] = clean_text(article['text'], **cleaning_params)

                # Подсчет слов в очищенном тексте
                if 'text_cleaned' in article:
                    article['word_count_cleaned'] = len(article['text_cleaned'].split())

                # Запись обработанной статьи
                outfile.write(json.dumps(article, ensure_ascii=False) + '\n')
                processed_count += 1

            except Exception as e:
                print(f"Ошибка при обработке статьи: {e}")
                skipped_count += 1
                continue

    return {
        'processed': processed_count,
        'skipped': skipped_count
    }


def main():
    """
    Основная функция для запуска обработки корпуса
    """
    # Параметры обработки
    input_file = 'vedomosti_news_corpus.jsonl'
    output_file = 'vedomosti_news_corpus_cleaned.jsonl'

    print("="*60)
    print("Запуск предварительной обработки корпуса текстов")
    print("="*60)
    print(f"Входной файл: {input_file}")
    print(f"Выходной файл: {output_file}")
    print()

    # Параметры очистки
    cleaning_params = {
        'remove_html_tags': True,
        'remove_special': True,
        'normalize_spaces': True,
        'lowercase': True,
        'filter_stopwords': True
    }

    print("Параметры обработки:")
    for param, value in cleaning_params.items():
        print(f"  - {param}: {value}")
    print()

    # Обработка корпуса
    print("Начало обработки...")
    stats = process_corpus(
        input_file=input_file,
        output_file=output_file,
        clean_title=True,
        clean_text_content=True,
        **cleaning_params
    )

    print()
    print("="*60)
    print("Обработка завершена!")
    print("="*60)
    print(f"Обработано статей: {stats['processed']}")
    print(f"Пропущено статей: {stats['skipped']}")
    print(f"Результаты сохранены в: {output_file}")
    print()

    # Пример обработанного текста
    print("Пример обработанного текста:")
    print("-"*60)
    with open(output_file, 'r', encoding='utf-8') as f:
        first_article = json.loads(f.readline())
        print(f"Оригинальный заголовок: {first_article.get('title', 'N/A')}")
        print(f"Очищенный заголовок: {first_article.get('title_cleaned', 'N/A')}")
        print()
        print(f"Оригинальный текст (первые 200 символов):")
        print(first_article.get('text', 'N/A')[:200])
        print()
        print(f"Очищенный текст (первые 200 символов):")
        print(first_article.get('text_cleaned', 'N/A')[:200])
        print()
        print(f"Количество слов (оригинал): {first_article.get('word_count', 'N/A')}")
        print(f"Количество слов (очищенный): {first_article.get('word_count_cleaned', 'N/A')}")


if __name__ == "__main__":
    main()
