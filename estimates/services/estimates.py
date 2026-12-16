"""Сохранение сметы: расчёт + цены из базы."""

import logging
from decimal import Decimal

from django.db import transaction

from ..models import Category, Estimate, EstimateLine, PriceItem
from .calculator import calculate, round_quantity
from .spec import Spec, SpecError

logger = logging.getLogger(__name__)


@transaction.atomic
def create_estimate(spec: Spec, customer: str = "") -> Estimate:
    quantities = calculate(spec)
    prices = {p.code: p for p in PriceItem.objects.filter(code__in=quantities)}
    missing = sorted(set(quantities) - set(prices))
    if missing:
        logger.error("Нет позиций в прайсе: %s", missing)
        raise SpecError(f"В прайсе нет позиций: {', '.join(missing)}")

    lines = [
        EstimateLine(
            name=item.name,
            unit=item.unit,
            category=item.category,
            quantity=round_quantity(quantities[code], item.unit),
            price=item.price,
        )
        for code, item in sorted(prices.items(), key=lambda pair: pair[1].name)
    ]
    lines += [
        EstimateLine(name=e.name, unit="усл.", category=Category.EXTRA, quantity=1, price=e.price)
        for e in spec.extras
    ]

    subtotal = sum((line.amount for line in lines), Decimal("0"))
    if spec.discount > subtotal:
        raise SpecError("Скидка не может быть больше стоимости работ и материалов")

    estimate = Estimate.objects.create(
        customer=customer,
        spec=spec.to_dict(),
        delivery=spec.delivery,
        discount=spec.discount,
        total=subtotal + spec.delivery - spec.discount,
    )
    for line in lines:
        line.estimate = estimate
    EstimateLine.objects.bulk_create(lines)
    logger.info("Создана смета %s, строк: %s", estimate.pk, len(lines))
    return estimate
