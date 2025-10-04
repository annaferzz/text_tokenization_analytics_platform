import requests
import json
import time
from bs4 import BeautifulSoup
from datetime import datetime
import re
from urllib.parse import urljoin, urlparse
import os

class VedomostiParser:
    def __init__(self):
        self.base_url = "https://www.vedomosti.ru"
        self.business_url = "https://www.vedomosti.ru/business"
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36'
        }
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        self.parsed_articles = []

    def get_page(self, url, timeout=10):
        """Получает HTML страницы"""
        try:
            response = self.session.get(url, timeout=timeout)
            response.raise_for_status()
            return response
        except requests.RequestException as e:
            print(f"Ошибка при получении страницы {url}: {e}")
            return None

    def extract_article_links(self, soup, base_url):
        """Извлекает ссылки на статьи из главной страницы"""
        links = []

        # Поиск ссылок на статьи в различных блоках
        article_selectors = [
    # Основные разделы
    'a[href*="/business/articles/"]',      # статьи о бизнесе
    'a[href*="/business/news/"]',          # новости бизнеса
    'a[href*="/economics/articles/"]',     # экономические статьи
    'a[href*="/economics/news/"]',         # экономические новости
    'a[href*="/finance/articles/"]',       # финансовые статьи
    'a[href*="/finance/news/"]',           # финансовые новости
    'a[href*="/investments/articles/"]',   # инвестиционные статьи
    'a[href*="/investments/news/"]',       # инвестиционные новости
    'a[href*="/technology/articles/"]',    # технологические статьи
    'a[href*="/technology/news/"]',        # технологические новости
    'a[href*="/politics/articles/"]',      # политические статьи
    'a[href*="/politics/news/"]',          # политические новости
    'a[href*="/society/articles/"]',       # общественные статьи
    'a[href*="/society/news/"]',           # общественные новости

    # Подразделы и специальные категории
    'a[href*="/realty/articles/"]',        # недвижимость статьи
    'a[href*="/realty/news/"]',            # недвижимость новости
    'a[href*="/media/articles/"]',         # медиа статьи
    'a[href*="/media/news/"]',             # медиа новости
    'a[href*="/management/articles/"]',    # менеджмент статьи
    'a[href*="/management/news/"]',        # менеджмент новости
    'a[href*="/lifestyle/articles/"]',     # стиль жизни статьи
    'a[href*="/sport/articles/"]',         # спортивный бизнес
    'a[href*="/sport/news/"]',             # спортивные новости

    # IT и технологии (подразделы)
    'a[href*="/technology/it_business/"]', # IT-бизнес
    'a[href*="/technology/telecom/"]',     # телекоммуникации

    # Специальные проекты
    'a[href*="/gorod/articles/"]',         # городские проекты
    'a[href*="/pobeda80/articles/"]',      # проект Победа-80
    'a[href*="/pobeda80/news/"]',          # новости Победа-80

    # Интервью и мнения
    'a[href*="/opinion/articles/"]',       # мнения
    'a[href*="/opinion/columns/"]',        # колонки
    'a[href*="/person/"]',                 # интервью с персонами

    # Региональные разделы
    'a[href*="/spb/"]',                    # Санкт-Петербург
    'a[href*="/northwest/"]',              # Северо-Запад
    'a[href*="/south/"]',                  # Юг России
]

        for selector in article_selectors:
            found_links = soup.select(selector)
            for link in found_links:
                href = link.get('href')
                if href:
                    full_url = urljoin(base_url, href)
                    if full_url not in links:
                        links.append(full_url)

        return links

    def parse_article_date(self, soup):
        """Извлекает дату публикации статьи"""
        date_selectors = [
            'time',
            '.article__date',
            '.article-date',
            '[datetime]',
            '.date'
        ]

        for selector in date_selectors:
            date_elem = soup.select_one(selector)
            if date_elem:
                # Проверяем атрибут datetime
                datetime_attr = date_elem.get('datetime')
                if datetime_attr:
                    return datetime_attr

                # Извлекаем текст даты
                date_text = date_elem.get_text().strip()
                if date_text:
                    return self.clean_date(date_text)

        return None

    def clean_date(self, date_text):
        """Очищает и нормализует дату"""
        date_text = re.sub(r'\s+', ' ', date_text.strip())

        date_patterns = [
            r'(\d{2}\.\d{2}\.\d{4})',          # DD.MM.YYYY
            r'(\d{1,2}\s+\w+\s+\d{4})',       # D месяц YYYY
            r'(\d{4}-\d{2}-\d{2})',           # YYYY-MM-DD
        ]

        for pattern in date_patterns:
            match = re.search(pattern, date_text)
            if match:
                return match.group(1)

        return date_text

    def parse_article_category(self, soup, url):
        """Извлекает категорию/рубрику статьи"""
        # Извлекаем категорию из URL
        url_parts = urlparse(url).path.split('/')
        if len(url_parts) > 1:
            category = url_parts[1]
            if category in ['business', 'politics', 'economics', 'society', 'technology']:
                return category

        # Поиск категории в HTML
        category_selectors = [
            '.article__rubric',
            '.breadcrumb',
            '.category',
            '.section',
            '[data-category]'
        ]

        for selector in category_selectors:
            category_elem = soup.select_one(selector)
            if category_elem:
                category_text = category_elem.get_text().strip()
                if category_text:
                    return category_text

        return 'business'

    def parse_single_article(self, url):
        """Парсит одну статью"""
        response = self.get_page(url)
        if not response:
            return None

        soup = BeautifulSoup(response.text, 'html.parser')

        # Извлечение заголовка
        title_selectors = [
            'h1',
            '.article__title',
            '.article-title',
            '.headline'
        ]

        title = None
        for selector in title_selectors:
            title_elem = soup.select_one(selector)
            if title_elem:
                title = title_elem.get_text().strip()
                break

        if not title:
            return None

        # Извлечение основного текста
        text_selectors = [
            '.article__text',
            '.article-content',
            '.content',
            '.article-body',
            '[data-module="ArticleContent"]'
        ]

        article_text = ""
        for selector in text_selectors:
            text_elems = soup.select(f"{selector} p")
            if text_elems:
                paragraphs = [p.get_text().strip() for p in text_elems if p.get_text().strip()]
                article_text = " ".join(paragraphs)
                break

        # Если не нашли текст в специальных блоках, берем все параграфы
        if not article_text:
            paragraphs = soup.select('p')
            if paragraphs:
                article_text = " ".join([p.get_text().strip() for p in paragraphs[:10] if p.get_text().strip()])

        if not article_text:
            return None

        # Извлечение даты
        date = self.parse_article_date(soup)

        # Извлечение категории
        category = self.parse_article_category(soup, url)

        article_data = {
            "title": title,
            "text": article_text,
            "date": date,
            "url": url,
            "category": category,
            "word_count": len(article_text.split())
        }

        return article_data

    def save_to_jsonl(self, filename="vedomosti_articles.jsonl"):
        """Сохраняет статьи в JSONL формат"""
        with open(filename, 'w', encoding='utf-8') as f:
            for article in self.parsed_articles:
                json.dump(article, f, ensure_ascii=False)
                f.write('\n')
        print(f"Сохранено {len(self.parsed_articles)} статей в файл {filename}")

    def get_article_links_from_main_page(self):
      """Получает ссылки на статьи из МНОЖЕСТВЕННЫХ разделов и страниц"""
      print("Получение ссылок из множественных разделов...")

      all_links = []

      # Добавляем все основные разделы для парсинга
      sections = [
          '/business',     # бизнес
          '/economics',    # экономика
          '/finance',      # финансы
          '/investments',  # инвестиции
          '/technology',   # технологии
          '/politics',     # политика
          '/society',      # общество
          '/realty',       # недвижимость
          '/media',        # медиа
          '/management',   # менеджмент
          '/sport'         # спорт
      ]

      for section in sections:
          section_url = f"{self.base_url}{section}"
          print(f"Парсинг раздела: {section}")

          # Парсим главную страницу раздела
          response = self.get_page(section_url)
          if not response:
              continue

          soup = BeautifulSoup(response.text, 'html.parser')
          links = self.extract_article_links(soup, self.base_url)

          # Парсим дополнительные страницы каждого раздела (2-10)
          for page in range(2, 11):  # страницы 2-10
              page_url = f"{section_url}?p={page}"
              print(f"  Страница {page}")

              page_response = self.get_page(page_url)
              if page_response:
                  page_soup = BeautifulSoup(page_response.text, 'html.parser')
                  page_links = self.extract_article_links(page_soup, self.base_url)
                  links.extend([link for link in page_links if link not in links])

              time.sleep(0.5)  # Короткая задержка между страницами

          # Добавляем уникальные ссылки в общий список
          for link in links:
              if link not in all_links:
                  all_links.append(link)

          print(f"  Найдено {len(links)} ссылок в разделе {section}")

      print(f"ВСЕГО найдено {len(all_links)} уникальных ссылок на статьи")
      return all_links


    def parse_articles(self, max_articles=None, delay=1):
        """Основной метод парсинга"""
        links = self.get_article_links_from_main_page()

        if not links:
            print("Не найдено ссылок для парсинга")
            return

        if max_articles:
            links = links[:max_articles]

        total_words = 0

        for i, url in enumerate(links, 1):
            print(f"Парсинг статьи {i}/{len(links)}: {url}")

            article = self.parse_single_article(url)
            if article:
                self.parsed_articles.append(article)
                total_words += article['word_count']
                print(f"Статья спарсена: {article['word_count']} слов")
            else:
                print("Не удалось спарсить статью")

            # Задержка между запросами
            if delay and i < len(links):
                time.sleep(delay)

        print(f"Парсинг завершен. Всего статей: {len(self.parsed_articles)}")
        print(f"Общее количество слов: {total_words}")

# Использование парсера
if __name__ == "__main__":
    parser = VedomostiParser()

    # Парсинг статей до достижения 50,000 слов
    parser.parse_articles(delay=2)

    # Сохранение в JSONL файл
    parser.save_to_jsonl("vedomosti_news_corpus.jsonl")
