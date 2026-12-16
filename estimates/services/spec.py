"""Описание заказа. Единая валидация для веб-формы, API и бота."""

from dataclasses import asdict, dataclass, field
from decimal import Decimal, InvalidOperation

GATE_KINDS = {"swing": "Распашные", "sliding": "Откатные"}
GATE_WIDTHS = {"swing": ("4", "5"), "sliding": ("4", "4.5", "5")}
FRAMES = {"frame": "Каркас", "mesh": "3D-сетка"}
FILLINGS = {
    "none": "Без зашивки",
    "sheet": "Профлист",
    "picket": "Штакетник в 1 ряд",
    "checker": "Штакетник шахматкой",
    "louver": "Ламели",
}
AUTOMATION = {"none": "Нет", "basic": "Базовая", "full": "Расширенная", "rack": "Только рейка"}
WICKETS = {"frame": "Отдельная (каркас)", "mesh": "Отдельная (3D-сетка)", "builtin": "Встроенная"}
FENCE_FILLINGS = {**{k: v for k, v in FILLINGS.items() if k != "none"}, "mesh": "3D-сетка",
                  "none": "Только каркас"}
MESH_HEIGHTS = ("1.5", "1.7", "2")
MESH_RODS = ("3", "4")
INSTALL = {"concrete": "Бутование", "piles": "Винтовые сваи"}
MAX_MONEY = Decimal("10000000")


class SpecError(ValueError):
    pass


def _check(value, allowed, label):
    if value not in allowed:
        raise SpecError(f"{label}: недопустимое значение {value!r}")


def _number(value, label, maximum):
    try:
        number = Decimal(str(value).replace(",", ".").strip())
    except InvalidOperation:
        raise SpecError(f"{label}: нужно число") from None
    if not number.is_finite() or not 0 <= number <= maximum:
        raise SpecError(f"{label}: значение должно быть от 0 до {maximum}")
    return number


@dataclass
class Gate:
    kind: str
    width: str
    frame: str = "frame"
    filling: str = "none"
    double_sided: bool = False
    automation: str = "none"

    def __post_init__(self):
        _check(self.kind, GATE_KINDS, "Тип ворот")
        _check(self.width, GATE_WIDTHS[self.kind], "Ширина ворот")
        _check(self.frame, FRAMES, "Основа ворот")
        _check(self.filling, FILLINGS, "Зашивка ворот")
        _check(self.automation, AUTOMATION, "Автоматика")
        if self.frame == "mesh" and self.filling != "none":
            raise SpecError("Ворота из 3D-сетки не зашиваются")
        if self.automation == "rack" and self.kind != "sliding":
            raise SpecError("Зубчатая рейка нужна только откатным воротам")


@dataclass
class Wicket:
    kind: str
    filling: str = "none"
    double_sided: bool = False

    def __post_init__(self):
        _check(self.kind, WICKETS, "Тип калитки")
        _check(self.filling, FILLINGS, "Зашивка калитки")
        if self.kind != "frame" and self.filling != "none":
            raise SpecError("Зашивается только отдельная калитка на каркасе")


@dataclass
class Section:
    length: Decimal
    filling: str
    install: str
    double_sided: bool = False
    height: str = "2"
    rod: str = "4"

    def __post_init__(self):
        self.length = _number(self.length, "Длина участка", Decimal("10000"))
        if self.length == 0:
            raise SpecError("Длина участка должна быть больше нуля")
        _check(self.filling, FENCE_FILLINGS, "Материал забора")
        _check(self.install, INSTALL, "Способ установки")
        _check(self.height, MESH_HEIGHTS, "Высота сетки")
        _check(self.rod, MESH_RODS, "Пруток")


@dataclass
class Extra:
    name: str
    price: Decimal

    def __post_init__(self):
        self.name = str(self.name).strip()
        if not self.name or len(self.name) > 200:
            raise SpecError("Название доп. работы: от 1 до 200 символов")
        self.price = _number(self.price, "Цена доп. работы", MAX_MONEY)


@dataclass
class Spec:
    gates: list = field(default_factory=list)
    wickets: list = field(default_factory=list)
    sections: list = field(default_factory=list)
    extras: list = field(default_factory=list)
    delivery: Decimal = Decimal("0")
    discount: Decimal = Decimal("0")

    def __post_init__(self):
        self.delivery = _number(self.delivery, "Доставка", MAX_MONEY)
        self.discount = _number(self.discount, "Скидка", MAX_MONEY)
        if not (self.gates or self.wickets or self.sections or self.extras):
            raise SpecError("Добавьте хотя бы одну позицию")

    @classmethod
    def from_dict(cls, data):
        if not isinstance(data, dict):
            raise SpecError("Параметры расчёта должны быть объектом")
        kinds = {"gates": Gate, "wickets": Wicket, "sections": Section, "extras": Extra}
        unknown = set(data) - set(kinds) - {"delivery", "discount"}
        if unknown:
            raise SpecError(f"Неизвестные поля: {', '.join(sorted(unknown))}")
        kwargs = {k: data[k] for k in ("delivery", "discount") if k in data}
        try:
            for key, klass in kinds.items():
                kwargs[key] = [klass(**item) for item in data.get(key, [])]
        except TypeError:
            raise SpecError("Неверный набор полей в позиции") from None
        return cls(**kwargs)

    def to_dict(self):
        """Словарь, пригодный для JSONField."""

        def plain(value):
            if isinstance(value, dict):
                return {k: plain(v) for k, v in value.items()}
            if isinstance(value, list):
                return [plain(v) for v in value]
            return str(value) if isinstance(value, Decimal) else value

        return plain(asdict(self))
