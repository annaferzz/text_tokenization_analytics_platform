"""
Универсальный модуль предобработки текста для приведения к стандарту перед токенизацией
Выполняет:
- Стандартизацию пунктуации и пробелов
- Замену числительных, URL и email на унифицированные токены
- Обработку русских сокращений
"""

import re
import json
from typing import Dict, List, Tuple


def replace_urls(text: str, token: str = '<URL>') -> str:
    """
    Замена URL-адресов на унифицированный токен

    Args:
        text: Исходный текст
        token: Токен для замены (по умолчанию <URL>)

    Returns:
        Текст с замененными URL
    """
    # Паттерн для URL (http, https, ftp, www)
    url_pattern = r'(?:http[s]?://|ftp://|www\.)[^\s<>"{}|\\^`\[\]]+'
    text = re.sub(url_pattern, token, text, flags=re.IGNORECASE)

    # Дополнительный паттерн для простых URL без протокола
    simple_url_pattern = r'\b[a-zA-Z0-9.-]+\.(com|ru|org|net|info|edu|gov|[a-z]{2})\b'
    text = re.sub(simple_url_pattern, token, text, flags=re.IGNORECASE)

    return text


def replace_emails(text: str, token: str = '<EMAIL>') -> str:
    """
    Замена email-адресов на унифицированный токен

    Args:
        text: Исходный текст
        token: Токен для замены (по умолчанию <EMAIL>)

    Returns:
        Текст с замененными email
    """
    # Паттерн для email адресов
    email_pattern = r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b'
    text = re.sub(email_pattern, token, text)

    return text


def replace_numbers(text: str, token: str = '<NUM>') -> str:
    """
    Замена числительных на унифицированный токен

    Args:
        text: Исходный текст
        token: Токен для замены (по умолчанию <NUM>)

    Returns:
        Текст с замененными числами
    """
    # Паттерн для чисел (целые, десятичные, с запятыми, проценты)
    # Сохраняем числа с единицами измерения вместе

    # Числа с процентами
    text = re.sub(r'\b\d+[.,]?\d*\s*%', token, text)

    # Числа с разделителями (пробелы, запятые)
    text = re.sub(r'\b\d+(?:[\s,]\d{3})*(?:[.,]\d+)?\b', token, text)

    # Простые числа
    text = re.sub(r'\b\d+\b', token, text)

    return text


def load_abbreviations(filepath: str = 'abbreviations.json') -> dict:
    """Загружает словарь сокращений из JSON-файла."""
    import os
    
    # Проверяем разные возможные пути
    possible_paths = [
        filepath,
        os.path.join(os.path.dirname(__file__), filepath),
        os.path.join(os.getcwd(), filepath)
    ]
    
    for path in possible_paths:
        try:
            with open(path, 'r', encoding='utf-8') as f:
                data = json.load(f)
                return data
        except FileNotFoundError:
            continue
    
    print(f"ВНИМАНИЕ: Файл со словарем сокращений не найден в путях: {possible_paths}")
    return {}


# Загружаем словарь при импорте модуля
ABBREVIATIONS = load_abbreviations()

def expand_abbreviations(text: str) -> str:
    """Расшифровывает сокращения, используя загруженный словарь."""
    # Сортируем по длине, чтобы "т.д." заменилось раньше, чем "г."
    sorted_abbr = sorted(ABBREVIATIONS.items(), key=lambda x: len(x[0]), reverse=True)

    for abbr, expansion in sorted_abbr:
        # Для сокращений с точками используем более гибкий паттерн
        if '.' in abbr:
            # Паттерн для сокращений с точками: начало слова + сокращение + конец слова или пробел/знак препинания
            pattern = r'(?<!\w)' + re.escape(abbr) + r'(?!\w)'
        else:
            # Обычные word boundaries для сокращений без точек
            pattern = r'\b' + re.escape(abbr) + r'\b'
        
        text = re.sub(pattern, expansion, text, flags=re.IGNORECASE)

    return text

def standardize_punctuation(text: str) -> str:
    """
    Стандартизация пунктуации

    Args:
        text: Исходный текст

    Returns:
        Текст со стандартизированной пунктуацией
    """
    # Замена различных видов кавычек на стандартные
    text = re.sub(r'[«»""„"❝❞〝〞〟＂]', '"', text)

    # Замена различных видов апострофов
    text = re.sub(r'[`´'']', "'", text)

    # Замена различных видов тире и дефисов на стандартный дефис
    text = re.sub(r'[‐‑‒–—―−]', '-', text)

    # Замена многоточий
    text = re.sub(r'…', '...', text)

    # Удаление множественных знаков препинания (оставляем одиночные)
    text = re.sub(r'([!?]){2,}', r'\1', text)
    text = re.sub(r'([.,;:]){2,}', r'\1', text)

    # Стандартизация многоточия
    text = re.sub(r'\.{4,}', '...', text)

    return text


def standardize_whitespace(text: str) -> str:
    """
    Стандартизация пробелов

    Args:
        text: Исходный текст

    Returns:
        Текст со стандартизированными пробелами
    """
    # Замена различных видов пробелов на обычный пробел
    text = re.sub(r'[\u00A0\u1680\u180E\u2000-\u200B\u202F\u205F\u3000\uFEFF]', ' ', text)

    # Удаление пробелов перед знаками препинания
    text = re.sub(r'\s+([,.!?;:])', r'\1', text)

    # Добавление пробела после знаков препинания (если его нет)
    text = re.sub(r'([,.!?;:])([^\s\d])', r'\1 \2', text)

    # Удаление множественных пробелов
    text = re.sub(r'\s+', ' ', text)

    # Удаление пробелов в начале и конце
    text = text.strip()

    # Удаление пробелов вокруг дефисов внутри слов
    text = re.sub(r'(\w)\s*-\s*(\w)', r'\1-\2', text)

    return text


def normalize_text(text: str,
                   replace_url: bool = True,
                   replace_email: bool = True,
                   replace_num: bool = True,
                   expand_abbr: bool = True,
                   std_punctuation: bool = True,
                   std_whitespace: bool = True,
                   url_token: str = '<URL>',
                   email_token: str = '<EMAIL>',
                   num_token: str = '<NUM>') -> str:
    """
    Полная нормализация текста

    Args:
        text: Исходный текст
        replace_url: Заменять ли URL
        replace_email: Заменять ли email
        replace_num: Заменять ли числа
        expand_abbr: Расшифровывать ли сокращения
        std_punctuation: Стандартизировать ли пунктуацию
        std_whitespace: Стандартизировать ли пробелы
        url_token: Токен для URL
        email_token: Токен для email
        num_token: Токен для чисел

    Returns:
        Нормализованный текст
    """
    if not text or not isinstance(text, str):
        return ""

    # Порядок обработки важен!

    # 1. Замена URL (до обработки email, так как URL могут содержать @)
    if replace_url:
        text = replace_urls(text, url_token)

    # 2. Замена email
    if replace_email:
        text = replace_emails(text, email_token)

    # 3. Стандартизация пунктуации (до расшифровки сокращений)
    if std_punctuation:
        text = standardize_punctuation(text)

    # 4. Расшифровка сокращений (до замены чисел)
    if expand_abbr:
        text = expand_abbreviations(text)

    # 5. Замена чисел
    if replace_num:
        text = replace_numbers(text, num_token)

    # 6. Стандартизация пробелов (в конце)
    if std_whitespace:
        text = standardize_whitespace(text)

    return text


def process_corpus(input_file: str,
                   output_file: str,
                   process_title: bool = True,
                   process_text: bool = True,
                   **normalization_params) -> Dict[str, int]:
    """
    Обработка корпуса текстов из JSONL файла

    Args:
        input_file: Путь к входному JSONL файлу
        output_file: Путь к выходному JSONL файлу
        process_title: Обрабатывать ли заголовки
        process_text: Обрабатывать ли основной текст
        **normalization_params: Параметры для функции normalize_text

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

                # Обработка заголовка
                if process_title and 'title_cleaned' in article:
                    article['title_normalized'] = normalize_text(
                        article['title_cleaned'],
                        **normalization_params
                    )

                # Обработка основного текста
                if process_text and 'text_cleaned' in article:
                    article['text_normalized'] = normalize_text(
                        article['text_cleaned'],
                        **normalization_params
                    )

                # Подсчет слов в нормализованном тексте
                if 'text_normalized' in article:
                    article['word_count_normalized'] = len(
                        article['text_normalized'].split()
                    )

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
    input_file = 'vedomosti_news_corpus_cleaned.jsonl'
    output_file = 'vedomosti_news_corpus_cleaned_normalized.jsonl'

    print("="*70)
    print("Запуск универсального модуля предобработки текста")
    print("="*70)
    print(f"Входной файл: {input_file}")
    print(f"Выходной файл: {output_file}")
    print()

    # Параметры нормализации
    normalization_params = {
        'replace_url': True,
        'replace_email': True,
        'replace_num': True,
        'expand_abbr': True,
        'std_punctuation': True,
        'std_whitespace': True,
        'url_token': '<URL>',
        'email_token': '<EMAIL>',
        'num_token': '<NUM>'
    }

    print("Параметры обработки:")
    print(f"  ✓ Замена URL на токен: {normalization_params['url_token']}")
    print(f"  ✓ Замена email на токен: {normalization_params['email_token']}")
    print(f"  ✓ Замена чисел на токен: {normalization_params['num_token']}")
    print(f"  ✓ Расшифровка сокращений: {len(ABBREVIATIONS)} вариантов")
    print(f"  ✓ Стандартизация пунктуации")
    print(f"  ✓ Стандартизация пробелов")
    print()

    # Обработка корпуса
    print("Начало обработки...")
    stats = process_corpus(
        input_file=input_file,
        output_file=output_file,
        process_title=True,
        process_text=True,
        **normalization_params
    )

    print()
    print("="*70)
    print("Обработка завершена!")
    print("="*70)
    print(f"Обработано статей: {stats['processed']}")
    print(f"Пропущено статей: {stats['skipped']}")
    print(f"Результаты сохранены в: {output_file}")
    print()


    print()
    print("="*70)


if __name__ == "__main__":
    main()
