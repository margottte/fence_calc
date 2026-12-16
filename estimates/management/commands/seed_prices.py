"""Заполняет прайс демонстрационными (вымышленными) ценами."""

from django.core.management.base import BaseCommand

from estimates.models import Category, PriceItem
from estimates.services import spec

M, W = Category.MATERIAL, Category.WORK


def demo_prices():
    """Список (код, название, единица, раздел, цена)."""
    rows = [
        ("screws", "Саморез кровельный (250 шт.)", "уп.", M, 900),
        ("sheet-single", "Профлист односторонний", "шт.", M, 1200),
        ("sheet-double", "Профлист двусторонний", "шт.", M, 1500),
        ("picket", "Штакетник металлический", "шт.", M, 150),
        ("louver-kit", "Комплект ламелей 2×2 м", "шт.", M, 8000),
        ("clamp", "Хомут крепёжный", "шт.", M, 50),
        ("rail", "Лага 40×20, 6 м", "шт.", M, 1100),
        ("post-long", "Столб 60×60, 3 м", "шт.", M, 1200),
        ("post-short", "Столб 60×60, 2 м", "шт.", M, 900),
        ("gravel", "Щебень", "меш.", M, 300),
        ("cement", "Цементно-песчаная смесь", "меш.", M, 300),
        ("pile-76", "Свая винтовая 76 мм", "шт.", M, 1400),
        ("pile-89", "Свая винтовая 89 мм", "шт.", M, 1600),
        ("cap-76", "Оголовок для сваи 76 мм", "шт.", M, 300),
        ("cap-89", "Оголовок для сваи 89 мм", "шт.", M, 350),
        ("corner", "Уголок 63, 6 м", "шт.", M, 3000),
        ("rack", "Зубчатая рейка", "м.п.", M, 700),
        ("drive-sliding-basic", "Привод откатных ворот", "комп.", M, 19000),
        ("drive-sliding-full", "Привод откатных ворот с фотоэлементами", "комп.", M, 23000),
        ("drive-swing-basic", "Привод распашных ворот", "комп.", M, 17000),
        ("drive-swing-full", "Привод распашных ворот расширенный", "комп.", M, 21000),
        ("connect-basic", "Подключение привода", "шт.", W, 7000),
        ("connect-full", "Подключение привода и фотоэлементов", "шт.", W, 10000),
        ("install-gate-sliding", "Монтаж откатных ворот", "шт.", W, 20000),
        ("install-gate-swing", "Монтаж распашных ворот", "шт.", W, 10000),
        ("install-wicket", "Монтаж калитки", "шт.", W, 4000),
        ("wicket-frame", "Калитка на каркасе с замком", "шт.", M, 12000),
        ("wicket-mesh", "Калитка из 3D-сетки с замком", "шт.", M, 12500),
        ("wicket-builtin", "Встроенная калитка с замком", "шт.", M, 9000),
    ]

    for kind, widths in spec.GATE_WIDTHS.items():
        for width in widths:
            base = 20000 + int(float(width) * 3000)
            extra = 5000 if kind == "sliding" else 0
            key = width.replace(".", "")
            title = f"{spec.GATE_KINDS[kind]} ворота {width} м"
            rows.append((f"gate-{kind}-{key}", title, "шт.", M, base + extra))
            rows.append((f"gate-{kind}-{key}-mesh", f"{title}, 3D-сетка", "шт.", M,
                         base + extra + 3000))
            if kind == "swing":
                rows.append((f"gate-{kind}-{key}-frame", f"{title}, каркас", "шт.", M,
                             base - 10000))

    install_prices = {"sheet": 1000, "picket": 1100, "checker": 1300, "louver": 2200,
                      "mesh": 700, "none": 800}
    for filling, price in install_prices.items():
        for method, label in spec.INSTALL.items():
            rows.append((
                f"install-{filling}-{method}",
                f"Монтаж забора: {spec.FENCE_FILLINGS[filling]} ({label.lower()})",
                "м.п.", W, price + (400 if method == "piles" else 0),
            ))

    for height in spec.MESH_HEIGHTS:
        for rod in spec.MESH_RODS:
            rows.append((
                f"mesh-{height.replace('.', '')}-{rod}",
                f"3D-панель {height}×2,5 м, пруток {rod} мм",
                "шт.", M, int(float(height) * 600) + int(rod) * 100,
            ))
    return rows


class Command(BaseCommand):
    help = "Добавляет недостающие демо-позиции прайса (существующие цены не меняет)"

    def handle(self, *args, **options):
        created = 0
        for code, name, unit, category, price in demo_prices():
            _, is_new = PriceItem.objects.get_or_create(
                code=code,
                defaults={"name": name, "unit": unit, "category": category, "price": price},
            )
            created += is_new
        self.stdout.write(f"Добавлено позиций: {created}")
