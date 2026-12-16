from decimal import Decimal as D

from django.test import SimpleTestCase

from estimates.services.calculator import calculate, round_quantity
from estimates.services.spec import Spec, SpecError


def calc(**data):
    return calculate(Spec.from_dict(data))


class CalculatorTests(SimpleTestCase):
    def test_sheet_fence_on_concrete(self):
        qty = calc(sections=[{"length": 23, "filling": "sheet", "install": "concrete"}])
        self.assertEqual(qty["sheet-single"], D("20"))
        self.assertEqual(qty["post-long"], D("9.2"))
        self.assertEqual(qty["screws"], D("0.8"))

    def test_sections_are_summed_before_rounding(self):
        part = {"length": 6, "filling": "picket", "install": "piles"}
        qty = calc(sections=[part, part])
        self.assertEqual(round_quantity(qty["pile-76"], "шт."), D("5"))  # не 3 + 3

    def test_sliding_gate_with_automation(self):
        qty = calc(gates=[{"kind": "sliding", "width": "5", "automation": "full"}])
        self.assertEqual(qty["pile-89"], 4)
        self.assertEqual(qty["rack"], 6)
        self.assertEqual(qty["connect-full"], 1)

    def test_rack_only_has_no_drive(self):
        qty = calc(gates=[{"kind": "sliding", "width": "4", "automation": "rack"}])
        self.assertIn("rack", qty)
        self.assertNotIn("drive-sliding-basic", qty)

    def test_filled_swing_gate_uses_frame_price(self):
        qty = calc(gates=[{"kind": "swing", "width": "4", "filling": "sheet"}])
        self.assertIn("gate-swing-4-frame", qty)
        self.assertNotIn("gate-swing-4", qty)

    def test_builtin_wicket_needs_no_piles(self):
        self.assertEqual(calc(wickets=[{"kind": "builtin"}]), {"wicket-builtin": 1})


class SpecValidationTests(SimpleTestCase):
    def test_invalid_specs(self):
        section = {"filling": "sheet", "install": "piles"}
        cases = [
            {},
            {"sections": [{**section, "length": -1}]},
            {"sections": [{**section, "length": "NaN"}]},
            {"gates": [{"kind": "swing", "width": "4.5"}]},
            {"gates": [{"kind": "swing", "width": "4", "automation": "rack"}]},
            {"gates": [{"kind": "swing", "width": "4", "color": "red"}]},
            {"wickets": [{"kind": "builtin", "filling": "sheet"}]},
        ]
        for data in cases:
            with self.subTest(data=data), self.assertRaises(SpecError):
                Spec.from_dict(data)
