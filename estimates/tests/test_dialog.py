from django.test import SimpleTestCase

from estimates.bot import dialog
from estimates.services.spec import Spec


def run(answers):
    flow = dialog.order()
    prompts = [next(flow)]
    try:
        for answer in answers:
            prompts.append(flow.send(answer))
    except StopIteration as finished:
        return finished.value, prompts
    raise AssertionError(f"Диалог не закончен: {prompts[-1]}")


class DialogTests(SimpleTestCase):
    def test_full_scenario_gives_valid_spec(self):
        result, _ = run([
            "Да", "Откатные", "4.5 м", "Каркас", "Профлист", "Да", "Только рейка", "Нет",
            "Нет",
            "Да", "12,5", "3D-сетка", "2 м", "4 мм", "Винтовые сваи", "Нет",
            "Нет", "5000", "0",
        ])
        spec = Spec.from_dict(result)
        self.assertEqual(spec.gates[0].automation, "rack")
        self.assertEqual(str(spec.sections[0].length), "12.5")

    def test_wrong_input_is_asked_again(self):
        _, prompts = run(["может быть", "Нет", "Нет", "Нет", "Нет", "abc", "100", "0"])
        self.assertIn("Выберите вариант", prompts[1][0])
        self.assertIn("Нужно корректное число", prompts[6][0])
