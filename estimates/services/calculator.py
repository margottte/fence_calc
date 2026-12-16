"""Чистый расчёт расхода материалов и работ. Не зависит от Django и базы данных."""

from collections import defaultdict
from decimal import ROUND_CEILING, Decimal

from .spec import Spec

D = Decimal

# Единицы, которые нельзя купить частично
WHOLE_UNITS = {"шт.", "уп.", "меш.", "комп."}
SCREWS_PER_PACK = D("250")


def calculate(spec: Spec) -> dict:
    """Возвращает {код позиции прайса: количество}, без округления."""
    qty = defaultdict(D)
    screws = D("0")

    for section in spec.sections:
        screws += _section(qty, section)
    for gate in spec.gates:
        screws += _gate(qty, gate)
    for wicket in spec.wickets:
        screws += _wicket(qty, wicket)

    if screws:
        qty["screws"] += screws / SCREWS_PER_PACK
    return dict(qty)


def round_quantity(quantity: Decimal, unit: str) -> Decimal:
    """Округляем только после суммирования, чтобы не покупать лишнее."""
    if unit in WHOLE_UNITS:
        return quantity.to_integral_value(rounding=ROUND_CEILING)
    return quantity.quantize(D("0.01"), rounding=ROUND_CEILING)


def _filling(qty, filling, width, double_sided) -> Decimal:
    """Добавляет материал зашивки, возвращает число саморезов."""
    if filling == "sheet":
        sheets = width / D("1.15")
        qty["sheet-double" if double_sided else "sheet-single"] += sheets
        return sheets * 10
    if filling in ("picket", "checker"):
        step = D("0.145") if filling == "picket" else D("0.0925")
        pickets = width / step
        qty["picket"] += pickets
        return pickets * 2
    if filling == "louver":
        qty["louver-kit"] += width / 2
    return D("0")


def _section(qty, s) -> Decimal:
    spans = s.length / (D("2") if s.filling == "louver" else D("2.5"))
    qty[f"install-{s.filling}-{s.install}"] += s.length
    screws = D("0")

    if s.filling == "mesh":
        qty[f"mesh-{s.height.replace('.', '')}-{s.rod}"] += spans
        qty["clamp"] += spans * 4
    elif s.filling == "louver":
        qty["louver-kit"] += s.length / 2
    else:
        qty["rail"] += s.length / 6 * 2
        screws = _filling(qty, s.filling, s.length, s.double_sided)

    if s.install == "concrete":
        qty["post-long"] += spans
        qty["gravel"] += spans
    else:
        for code in ("post-short", "pile-76", "cap-76"):
            qty[code] += spans
        qty["cement"] += spans / 2
    return screws


def _gate(qty, g) -> Decimal:
    width = D(g.width)
    code = f"gate-{g.kind}-{g.width.replace('.', '')}"
    # Готовые распашные ворота и каркас под зашивку стоят по-разному
    if g.frame == "mesh":
        code += "-mesh"
    elif g.kind == "swing" and g.filling != "none":
        code += "-frame"
    qty[code] += 1
    qty[f"install-gate-{g.kind}"] += 1
    screws = _filling(qty, g.filling, width, g.double_sided)

    if g.kind == "sliding":
        qty["corner"] += 1
        qty["pile-89" if width >= 5 else "pile-76"] += 4
        qty["cement"] += 3 if width >= 5 else 2
        qty["gravel"] += 4
    else:
        for name in ("pile-89", "cap-89", "cement", "gravel"):
            qty[name] += 2

    if g.automation in ("basic", "full"):
        qty[f"drive-{g.kind}-{g.automation}"] += 1
        full_connect = g.kind == "sliding" and g.automation == "full"
        qty["connect-full" if full_connect else "connect-basic"] += 1
    if g.kind == "sliding" and g.automation != "none":
        qty["rack"] += width + 1
    return screws


def _wicket(qty, w) -> Decimal:
    qty[f"wicket-{w.kind}"] += 1
    if w.kind == "builtin":
        return D("0")
    for code in ("install-wicket", "pile-76", "cap-76", "cement", "gravel"):
        qty[code] += 1
    if w.filling == "louver":
        qty["louver-kit"] += D("0.5")
        return D("0")
    return _filling(qty, w.filling, D("1"), w.double_sided)
