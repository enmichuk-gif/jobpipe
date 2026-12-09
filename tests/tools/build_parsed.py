import json

STEM = "hh-140152921"
input_text = open(f"data/cleaned/{STEM}.txt", encoding="utf-8").read()
lines = [ln for ln in input_text.split("\n")]


def section_lines(start_marker, end_markers):
    """Собрать строки раздела между маркером начала и первым маркером окончания."""
    out = []
    capture = False
    for ln in lines:
        s = ln.strip()
        if s == start_marker:
            capture = True
            continue
        if capture:
            if any(s == em for em in end_markers):
                break
            if s:
                out.append(s)
    return out


must_have = section_lines("Требования:", ["Будет плюсом"])
bonus = section_lines("Будет плюсом", ["Условия:"])
key_skills = section_lines("Ключевые навыки", ["Где предстоит работать"])

nice_to_have = bonus + key_skills

parsed = {
    "source": "hh",
    "source_url": "https://hh.ru/vacancy/140152921",
    "external_id": "140152921",
    "company": "«Передовые Платежные Решения» РАЗВИТИЕ ПРОДУКТОВ",
    "title": "Владелец продукта PPR Pay (B2B-платежи)",
    "location": "Москва, Сокол, Ленинградский проспект, 72к2",
    "work_format": "гибрид",
    "salary_from": None,
    "salary_to": None,
    "currency": None,
    "description": input_text,
    "requirements": {
        "must_have": must_have,
        "nice_to_have": nice_to_have,
    },
    "raw": input_text,
    "raw_text": input_text,
    "message_file": f"data/process-one-vacancy-messages/{STEM}.txt",
    "raw_file": f"data/raw/{STEM}.html",
    "input_file": f"data/cleaned/{STEM}.txt",
    "status": "new",
}

out_path = f"data/parsed/{STEM}.json"
with open(out_path, "w", encoding="utf-8") as f:
    json.dump(parsed, f, ensure_ascii=False, indent=2)

print("must_have:", len(must_have))
print("nice_to_have:", len(nice_to_have))
print("written:", out_path)
