from decimal import Decimal

from django.core.validators import MinValueValidator
from django.db import models


class Category(models.TextChoices):
    WORK = "work", "Работы"
    MATERIAL = "material", "Материалы"
    EXTRA = "extra", "Дополнительно"


class PriceItem(models.Model):
    code = models.SlugField("Код", max_length=64, unique=True)
    name = models.CharField("Название", max_length=200)
    unit = models.CharField("Ед. изм.", max_length=16)
    category = models.CharField("Раздел", max_length=16, choices=Category.choices)
    price = models.DecimalField(
        "Цена", max_digits=10, decimal_places=2, validators=[MinValueValidator(Decimal("0"))]
    )

    class Meta:
        ordering = ["category", "name"]
        verbose_name = "Позиция прайса"
        verbose_name_plural = "Прайс-лист"

    def __str__(self):
        return self.name


class Estimate(models.Model):
    customer = models.CharField("Клиент", max_length=200, blank=True)
    spec = models.JSONField("Параметры расчёта")
    delivery = models.DecimalField("Доставка", max_digits=10, decimal_places=2, default=0)
    discount = models.DecimalField("Скидка", max_digits=10, decimal_places=2, default=0)
    total = models.DecimalField("Итого", max_digits=12, decimal_places=2, default=0)
    created_at = models.DateTimeField("Создана", auto_now_add=True, db_index=True)

    class Meta:
        ordering = ["-created_at", "-pk"]
        verbose_name = "Смета"
        verbose_name_plural = "Сметы"

    def __str__(self):
        return f"Смета №{self.pk}"


class EstimateLine(models.Model):
    """Строка сметы. Название и цена копируются из прайса на момент расчёта."""

    estimate = models.ForeignKey(Estimate, on_delete=models.CASCADE, related_name="lines")
    name = models.CharField("Название", max_length=200)
    unit = models.CharField("Ед. изм.", max_length=16)
    category = models.CharField("Раздел", max_length=16, choices=Category.choices)
    quantity = models.DecimalField("Кол-во", max_digits=10, decimal_places=2)
    price = models.DecimalField("Цена", max_digits=10, decimal_places=2)

    class Meta:
        ordering = ["pk"]

    @property
    def amount(self):
        return self.quantity * self.price
