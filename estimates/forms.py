from django import forms

from .services import spec


def choices(mapping):
    return list(mapping.items())


def optional(mapping):
    """Пустой первый пункт: пока он выбран, блок считается незаполненным."""
    return [("", "—"), *mapping.items()]


def select(label, items, **kwargs):
    """Список с начальным значением, чтобы нетронутая форма не считалась изменённой."""
    return forms.ChoiceField(label=label, choices=items, initial=items[0][0], **kwargs)


def values(items, suffix=""):
    return [(v, f"{v}{suffix}") for v in items]


class OrderForm(forms.Form):
    customer = forms.CharField(label="Клиент", max_length=200, required=False)
    delivery = forms.DecimalField(label="Доставка, руб.", min_value=0, initial=0)
    discount = forms.DecimalField(label="Скидка, руб.", min_value=0, initial=0)


class GateForm(forms.Form):
    kind = forms.ChoiceField(label="Тип", choices=optional(spec.GATE_KINDS))
    width = select("Ширина", values(spec.GATE_WIDTHS["sliding"], " м"))
    frame = select("Основа", choices(spec.FRAMES))
    filling = select("Зашивка", choices(spec.FILLINGS))
    double_sided = forms.BooleanField(label="Двусторонний лист", required=False)
    automation = select("Автоматика", choices(spec.AUTOMATION))


class WicketForm(forms.Form):
    kind = forms.ChoiceField(label="Тип", choices=optional(spec.WICKETS))
    filling = select("Зашивка", choices(spec.FILLINGS))
    double_sided = forms.BooleanField(label="Двусторонний лист", required=False)


class SectionForm(forms.Form):
    length = forms.DecimalField(label="Длина, м", min_value=0.1, max_value=10000)
    filling = forms.ChoiceField(label="Материал", choices=optional(spec.FENCE_FILLINGS))
    install = select("Установка", choices(spec.INSTALL))
    double_sided = forms.BooleanField(label="Двусторонний лист", required=False)
    height = forms.ChoiceField(label="Высота сетки", initial="2",
                               choices=values(spec.MESH_HEIGHTS, " м"))
    rod = forms.ChoiceField(label="Пруток", initial="4", choices=values(spec.MESH_RODS, " мм"))


class ExtraForm(forms.Form):
    name = forms.CharField(label="Работа", max_length=200)
    price = forms.DecimalField(label="Цена, руб.", min_value=0)


FORMSETS = {
    "gates": ("Ворота", forms.formset_factory(GateForm, extra=1, max_num=5, validate_max=True)),
    "wickets": ("Калитки",
                forms.formset_factory(WicketForm, extra=1, max_num=5, validate_max=True)),
    "sections": ("Участки забора",
                 forms.formset_factory(SectionForm, extra=2, max_num=20, validate_max=True)),
    "extras": ("Доп. работы",
               forms.formset_factory(ExtraForm, extra=2, max_num=20, validate_max=True)),
}
