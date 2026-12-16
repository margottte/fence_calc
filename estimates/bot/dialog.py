"""Сценарий опроса как генератор. Не зависит от Telegram, поэтому легко тестируется.

Генератор отдаёт (вопрос, варианты) и получает ответ пользователя.
Результат (return) - словарь для Spec.from_dict.
"""

from ..services import spec

YES_NO = ["Да", "Нет"]


def ask(question, mapping):
    """Вопрос с выбором из {код: подпись}. Повторяется, пока ответ не подойдёт."""
    codes = {label: code for code, label in mapping.items()}
    answer = yield question, list(codes)
    while answer not in codes:
        answer = yield f"Выберите вариант из списка. {question}", list(codes)
    return codes[answer]


def confirm(question):
    return (yield from ask(question, {True: YES_NO[0], False: YES_NO[1]}))


def ask_number(question, *, positive=False):
    answer = yield question, []
    while True:
        try:
            number = float(answer.replace(",", ".").replace(" ", ""))
        except ValueError:
            number = -1
        if (0 < number if positive else 0 <= number) and number <= 10000000:
            return str(number)
        answer = yield f"Нужно корректное число. {question}", []


def ask_filling(item):
    item["filling"] = yield from ask("Зашивка?", spec.FILLINGS)
    if item["filling"] == "sheet":
        item["double_sided"] = yield from confirm("Лист двусторонний?")


def gate():
    item = {"kind": (yield from ask("Тип ворот?", spec.GATE_KINDS))}
    widths = {w: f"{w} м" for w in spec.GATE_WIDTHS[item["kind"]]}
    item["width"] = yield from ask("Ширина?", widths)
    item["frame"] = yield from ask("Основа?", spec.FRAMES)
    if item["frame"] == "frame":
        yield from ask_filling(item)
    automation = dict(spec.AUTOMATION)
    if item["kind"] != "sliding":
        del automation["rack"]
    item["automation"] = yield from ask("Автоматика?", automation)
    return item


def wicket():
    item = {"kind": (yield from ask("Тип калитки?", spec.WICKETS))}
    if item["kind"] == "frame":
        yield from ask_filling(item)
    return item


def section():
    item = {"length": (yield from ask_number("Длина участка, м?", positive=True))}
    item["filling"] = yield from ask("Материал?", spec.FENCE_FILLINGS)
    if item["filling"] == "sheet":
        item["double_sided"] = yield from confirm("Лист двусторонний?")
    if item["filling"] == "mesh":
        item["height"] = yield from ask("Высота?", {h: f"{h} м" for h in spec.MESH_HEIGHTS})
        item["rod"] = yield from ask("Пруток?", {r: f"{r} мм" for r in spec.MESH_RODS})
    item["install"] = yield from ask("Установка?", spec.INSTALL)
    return item


def extra():
    name = yield "Название работы?", []
    while not 0 < len(name.strip()) <= 200:
        name = yield "От 1 до 200 символов. Название работы?", []
    return {"name": name, "price": (yield from ask_number("Цена, руб.?"))}


def order():
    result = {}
    for key, question, step in (
        ("gates", "Добавить ворота?", gate),
        ("wickets", "Добавить калитку?", wicket),
        ("sections", "Добавить участок забора?", section),
        ("extras", "Добавить доп. работу?", extra),
    ):
        result[key] = []
        while len(result[key]) < 5 and (yield from confirm(question)):
            result[key].append((yield from step()))
    result["delivery"] = yield from ask_number("Стоимость доставки, руб.?")
    result["discount"] = yield from ask_number("Скидка, руб.?")
    return result
