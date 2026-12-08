import re
import sys
from bs4 import BeautifulSoup

html_path = sys.argv[1]
out_path = sys.argv[2]

with open(html_path, encoding="utf-8") as f:
    html = f.read()

soup = BeautifulSoup(html, "lxml")

# Удаляем совсем нетекстовое и служебное.
for tag in soup(["script", "style", "noscript", "svg", "iframe", "template", "canvas"]):
    tag.decompose()

# Хром интерфейса, который не часть текста вакансии.
chrome_selectors = [
    "header", "footer", "nav", "aside",
    "[class*='menu']", "[id*='menu']",
    "[class*='nav']", "[id*='nav']",
    "[class*='header']", "[id*='header']",
    "[class*='footer']", "[id*='footer']",
    "[class*='sidebar']", "[id*='sidebar']",
    "[class*='ads']", "[id*='ads']",
    "[class*='banner']", "[id*='banner']",
    "[class*='cookie']", "[id*='cookie']",
    "[class*='popup']", "[id*='popup']",
    "[class*='modal']", "[id*='modal']",
    "[class*='vacancy-response']", "[id*='vacancy-response']",
    "[data-qa*='response']", "[data-qa*='apply']",
    "[class*='clippy']", "[id*='clippy']",
    "[class*='vacancy-map']", "[id*='vacancy-map']",
]
for sel in chrome_selectors:
    for el in soup.select(sel):
        el.decompose()

# Текст с сохранением границ блочных элементов.
text = soup.get_text("\n")

# Блоки интерфейса hh.ru, не относящиеся к тексту вакансии (запрос телефона,
# вход, согласие с конфиденциальностью, карта, подвал, виджеты).
CHROME_LINES = {
    "Напишите телефон, чтобы работодатель мог связаться с вами",
    "Номер телефона",
    "Продолжить",
    "Продолжая, вы принимаете",
    "соглашение",
    "и",
    "политику конфиденциальности",
    "Твоя карьера –",
    "твое решение",
    "Показать на большой карте",
    "Dream Job",
    "Отзывы о компании",
    "Вакансии из других подборок в Москве",
}

# Нормализация пробелов внутри строк, удаление хрома и пустых строк.
lines = []
for line in text.split("\n"):
    line = re.sub(r"[ \t\u00a0]+", " ", line).strip()
    if not line or line in CHROME_LINES:
        continue
    lines.append(line)

cleaned = "\n".join(lines)

# Схлопываем более 2 переносов подряд до 2.
cleaned = re.sub(r"\n{3,}", "\n\n", cleaned).strip()

# Удаляем повторяющиеся однострочные хром-фрагменты, которые могли остаться
# между блоками (например, раздельные части фразы согласия).
cleaned = re.sub(r"\n(соглашение|политику конфиденциальности)\n", "\n", cleaned)

with open(out_path, "w", encoding="utf-8") as f:
    f.write(cleaned)

print("chars:", len(cleaned))
