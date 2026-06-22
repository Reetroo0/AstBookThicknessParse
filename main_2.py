import asyncio
import aiohttp
import re
import sys
from bs4 import BeautifulSoup

headers = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36"
}

THICKNESS_TARGET = 28  # Толщина книги
BASE_URL = "https://ast.ru/series/eksklyuzivnaya-klassika-1077509/?PAGEN_1="
OUTPUT_FILE = "book_links.txt"
RESULT_PARSE = f"books_{str(THICKNESS_TARGET).replace('.', '_')}.txt"


# ============================================================
# Парсер ссылок (синхронный, без изменений)
# ============================================================
def parse_book_links():
    import requests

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


# ============================================================
# Та же функция parse(), что у тебя — без изменений!
# ============================================================
def parse(html_text, target_thickness):
    soup = BeautifulSoup(html_text, "lxml")
    cover_info = soup.find('div', class_='cover-info__text')
    if not cover_info:
        return None

    size_text = cover_info.find('b', string=re.compile(r'\d+\s*х\s*\d+\s*x\s*(\d{1,3}|\d{1,2}\.\d{1,2})\s*мм'))
    if not size_text:
        return None

    match = re.search(r'x\s*(\d{1,3}|\d{1,2}\.\d{1,2})\s*мм', size_text.get_text())
    if not match:
        return None

    thickness = match.group(1)
    try:
        thickness_float = float(thickness)
        if target_thickness == thickness_float:
            return thickness
        return None
    except ValueError:
        return None


# ============================================================
# Асинхронная часть
# ============================================================
async def fetch(session, url):
    try:
        async with session.get(url, headers=headers, timeout=20) as response:
            if response.status != 200:
                return None
            return await response.text()
    except Exception:
        return None


async def worker(session, url, progress, total):
    html = await fetch(session, url)
    progress[0] += 1
    if not html:
        return None

    thickness = parse(html, THICKNESS_TARGET)
    if thickness:
        return (url, thickness)
    return None


async def spinner(progress, total):
    symbols = ['|', '/', '-', '\\']
    i = 0
    while progress[0] < total:
        sys.stdout.write(f"\r{symbols[i % len(symbols)]} Обработано {progress[0]}/{total}")
        sys.stdout.flush()
        i += 1
        await asyncio.sleep(0.1)
    sys.stdout.write(f"\rГотово! Обработано {progress[0]}/{total}\n")
    sys.stdout.flush()


async def main_async():
    with open("book_links.txt", "r", encoding="utf-8") as f:
        links = [line.strip() for line in f if line.strip()]
    total = len(links)
    progress = [0]

    print(f"Начинаю обработку {total} книг...\n")

    async with aiohttp.ClientSession() as session:
        spinner_task = asyncio.create_task(spinner(progress, total))
        tasks = [worker(session, url, progress, total) for url in links]
        results = await asyncio.gather(*tasks)
        await spinner_task

    matches = [r for r in results if r]
    if matches:
        with open(RESULT_PARSE, "w", encoding="utf-8") as f:
            for url, thickness in matches:
                f.write(f"{url} (толщина: {thickness} мм)\n")
        print(f"\nНайдено {len(matches)} книг толщиной {THICKNESS_TARGET} мм. Результат в {RESULT_PARSE}")
    else:
        print(f"\nКниги толщиной {THICKNESS_TARGET} мм не найдены.")
        with open(RESULT_PARSE, "w", encoding="utf-8") as f:
            f.write("Ничего не найдено.\n")


# ============================================================
# Точка входа (переключение через комментарий)
# ============================================================
if __name__ == "__main__":
    # parse_book_links()
    asyncio.run(main_async())
