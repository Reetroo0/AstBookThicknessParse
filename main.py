import time
import requests
from bs4 import BeautifulSoup
import re

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

THICKNESS_TARGET = 31 # Толщина книги
BASE_URL = "https://ast.ru/series/eksklyuzivnaya-klassika-1077509/?PAGEN_1="
OUTPUT_FILE = "book_links.txt"
RESULT_PARSE = f"books_{str(THICKNESS_TARGET).replace('.', '_')}.txt"

# Функция для парсинга ссылок на книги
def parse_book_links():
    all_book_links = set()
    page = 1

    while True:
        url = f"{BASE_URL}{page}"
        print(f"Обрабатывается страница: {url}")
        response = requests.get(url, headers=headers)

        if response.status_code == 200:
            soup = BeautifulSoup(response.text, 'html.parser')
            links = soup.find_all('a', class_=['card__img-link', 'card__title'])
            book_links = set(link['href'] for link in links if link.get('href'))

            if not book_links:
                print("Ссылки на книги не найдены. Завершение парсинга.")
                break

            all_book_links.update(book_links)
            page += 1
        else:
            print(f"Ошибка: Не удалось получить страницу {url}. Код статуса: {response.status_code}")
            break

    with open(OUTPUT_FILE, "w", encoding="utf-8") as file:
        for link in all_book_links:
            full_link = f"https://ast.ru{link}"
            file.write(f"{full_link}\n")

    print(f"\nСсылки сохранены в файл {OUTPUT_FILE}")
    return all_book_links

# Функция для парсинга книги нужной толщины
def parse(response, target_thickness):
    response.encoding = 'utf-8'
    soup = BeautifulSoup(response.text, "lxml")
    cover_info = soup.find('div', class_='cover-info__text')
    if not cover_info:
        print("Ошибка: Не найден блок cover-info__text")
        return None

    size_text = cover_info.find('b', string=re.compile(r'\d+\s*х\s*\d+\s*x\s*(\d{1,3}|\d{1,2}\.\d{1,2})\s*мм'))
    if not size_text:
        print("Ошибка: Не найден тег <b> с размерами")
        return None

    match = re.search(r'x\s*(\d{1,3}|\d{1,2}\.\d{1,2})\s*мм', size_text.get_text())
    if not match:
        print(f"Ошибка: Не удалось извлечь толщину из текста: {size_text}")
        return None

    thickness = match.group(1)
    try:
        thickness_float = float(thickness)
        if target_thickness == thickness_float:
            return thickness
        return None
    except ValueError:
        print(f"Ошибка: Не удалось преобразовать толщину {thickness} в число")
        return None

# Основная функция для обработки ссылок на книги
def main():
    matching_books = []

    try:
        with open('book_links.txt', 'r', encoding='utf-8') as file:
            for link in file:
                link = link.strip()
                response = requests.get(link, headers=headers)
                if response.status_code == 200:
                    thickness = parse(response, THICKNESS_TARGET)
                    if thickness:
                        matching_books.append((link, thickness))
                        print(f"Подходящая книга (толщина {thickness} мм): {link}")
                        # Записываем сразу в файл
                        with open(RESULT_PARSE, 'a', encoding='utf-8') as file:
                            file.write(f"{link} (толщина: {thickness} мм)\n")
                else:
                    print(f"Ошибка: Не удалось получить страницу {link}. Код статуса: {response.status_code}")
                time.sleep(1)

    except KeyboardInterrupt:
        print("\nПрограмма прервана")
        # Сохраняем накопленные результаты, если они есть
        if matching_books:
            print(f"\nСохранение промежуточных результатов в {RESULT_PARSE}")
        else:
            print(f"\nКниги с толщиной около {THICKNESS_TARGET} мм не найдены")
            with open(RESULT_PARSE, 'w', encoding='utf-8') as file:
                file.write(f"Книги с толщиной около {THICKNESS_TARGET} мм не найдены\n")

    # Финальный вывод результатов
    if matching_books:
        print(f"\nСсылки на книги с толщиной около {THICKNESS_TARGET} мм:")
        for link, thickness in matching_books:
            print(link)
        print(f"\nРезультаты сохранены в файл {RESULT_PARSE}")
    else:
        print(f"\nКниги с толщиной около {THICKNESS_TARGET} мм не найдены")
        with open(RESULT_PARSE, 'w', encoding='utf-8') as file:
            file.write(f"Книги с толщиной около {THICKNESS_TARGET} мм не найдены\n")
        print(f"\nПустой результат сохранён в файл {RESULT_PARSE}")


if __name__ == "__main__":
    #parse_book_links()
    main()






