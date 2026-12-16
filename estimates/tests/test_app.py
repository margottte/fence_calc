from decimal import Decimal as D
from itertools import product

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from estimates.forms import FORMSETS
from estimates.management.commands.seed_prices import demo_prices
from estimates.models import Estimate, PriceItem
from estimates.services import spec as s
from estimates.services.calculator import calculate
from estimates.services.estimates import create_estimate

WICKET = {"wickets": [{"kind": "builtin"}]}


class BaseTest(TestCase):
    @classmethod
    def setUpTestData(cls):
        call_command("seed_prices", verbosity=0, stdout=open("/dev/null", "w"))
        cls.user = User.objects.create_user("manager", password="test-pass")

    def make(self, **data):
        return create_estimate(s.Spec.from_dict(data or WICKET), "Иван")


class PriceListTests(BaseTest):
    def test_every_possible_position_has_a_price(self):
        codes = {row[0] for row in demo_prices()}
        specs = []
        for kind, frame, filling, auto in product(s.GATE_KINDS, s.FRAMES, s.FILLINGS, s.AUTOMATION):
            if (frame == "mesh" and filling != "none") or (auto == "rack" and kind == "swing"):
                continue
            for width in s.GATE_WIDTHS[kind]:
                gate = {"kind": kind, "width": width, "frame": frame, "filling": filling,
                        "automation": auto}
                specs.append({"gates": [gate]})
        for filling, install, height, rod in product(
            s.FENCE_FILLINGS, s.INSTALL, s.MESH_HEIGHTS, s.MESH_RODS
        ):
            specs.append({"sections": [{"length": 10, "filling": filling, "install": install,
                                        "height": height, "rod": rod}]})
        specs += [{"wickets": [{"kind": kind}]} for kind in s.WICKETS]
        for data in specs:
            self.assertEqual(set(calculate(s.Spec.from_dict(data))) - codes, set(), data)

    def test_old_estimate_keeps_price(self):
        estimate = self.make()
        PriceItem.objects.filter(code="wicket-builtin").update(price=1)
        estimate.refresh_from_db()
        self.assertEqual(estimate.total, D("9000"))

    def test_total_includes_extras_delivery_discount(self):
        estimate = self.make(extras=[{"name": "Демонтаж", "price": 5000}], delivery=1000,
                             discount=500)
        self.assertEqual(estimate.total, D("5500"))


class WebTests(BaseTest):
    def form_data(self, **overrides):
        data = {"customer": "Пётр", "delivery": "1000", "discount": "0"}
        for key, (_, formset_class) in FORMSETS.items():
            formset = formset_class(prefix=key)
            data.update({f"{key}-TOTAL_FORMS": str(len(formset)), f"{key}-INITIAL_FORMS": "0"})
            # то, что отправит браузер из нетронутой формы
            for form in formset:
                for field in form:
                    if field.field.widget.input_type != "checkbox":
                        value = field.value()
                        data[field.html_name] = "" if value is None else value
        data.update({"extras-0-name": "Демонтаж", "extras-0-price": "3000"})
        return data | overrides

    def test_login_required(self):
        response = self.client.get(reverse("estimates:list"))
        self.assertEqual(response.status_code, 302)

    def test_create_from_form(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("estimates:create"), self.form_data())
        estimate = Estimate.objects.get()
        self.assertRedirects(response, reverse("estimates:detail", args=[estimate.pk]))
        self.assertEqual(estimate.total, D("4000"))

    def test_filled_blocks_are_included(self):
        self.client.force_login(self.user)
        self.client.post(reverse("estimates:create"), self.form_data(**{
            "gates-0-kind": "sliding",
            "sections-1-filling": "sheet",
            "sections-1-length": "10",
        }))
        spec = Estimate.objects.get().spec
        self.assertEqual((len(spec["gates"]), len(spec["sections"]), spec["wickets"]), (1, 1, []))

    def test_too_big_discount_shows_error(self):
        self.client.force_login(self.user)
        response = self.client.post(reverse("estimates:create"),
                                    self.form_data(discount="999999"))
        self.assertContains(response, "Скидка не может быть больше")
        self.assertFalse(Estimate.objects.exists())

    def test_pdf_and_delete(self):
        self.client.force_login(self.user)
        estimate = self.make()
        response = self.client.get(reverse("estimates:pdf", args=[estimate.pk]))
        self.assertTrue(response.content.startswith(b"%PDF"))
        url = reverse("estimates:delete", args=[estimate.pk])
        self.assertEqual(self.client.get(url).status_code, 405)
        self.client.post(url)
        self.assertFalse(Estimate.objects.exists())


class ApiTests(BaseTest):
    def test_anonymous_is_rejected(self):
        self.assertEqual(self.client.get("/api/estimates/").status_code, 403)

    def test_create_estimate(self):
        self.client.force_login(self.user)
        response = self.client.post("/api/estimates/", {"spec": WICKET},
                                    content_type="application/json")
        self.assertEqual(response.status_code, 201)
        self.assertEqual(response.json()["total"], "9000.00")

    def test_bad_spec_returns_400(self):
        self.client.force_login(self.user)
        for bad in ({}, [], {"gates": [1]}):
            response = self.client.post("/api/estimates/", {"spec": bad},
                                        content_type="application/json")
            self.assertEqual(response.status_code, 400, bad)

    def test_only_staff_changes_prices(self):
        self.client.force_login(self.user)
        url = f"/api/prices/{PriceItem.objects.first().pk}/"
        response = self.client.patch(url, {"price": "1"}, content_type="application/json")
        self.assertEqual(response.status_code, 403)
