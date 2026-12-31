"""The choice of modes in the round (build.py --modes)."""
import argparse
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402

DYNAMIC, AUTO, COMFORT, INDIVIDUAL, EFFICIENCY = 1, 2, 3, 4, 6    # as the car hears them
WAIT = "wait 1300"


class Choice(unittest.TestCase):
    def test_own_order(self):
        self.assertEqual(build.chosen("Efficiency, auto,dynamic"), ["efficiency", "auto", "dynamic"])

    def test_refused(self):
        for wrong in ("", "comfort", "comfort,comfort", "comfort,race", "comfort,,auto"):
            self.assertRaises(argparse.ArgumentTypeError, build.chosen, wrong)

    def test_every_train_has_every_mode(self):
        for name, train in build.TRAINS.items():
            numbers = [train[m.upper()] for m in build.MODES]
            self.assertEqual(len(set(numbers)), len(build.MODES), name)

    def test_numbers_names_and_order_belong_together(self):
        train = {"EFFICIENCY": 11, "AUTO": 22, "COMFORT": 33}
        made = build.with_round(train, ["auto", "efficiency", "comfort"])
        self.assertEqual((made["ITEMS"], made["MODELS"], made["NAMES"]), ("4, 2, 3", "22, 11, 33", '"Auto", "Efficiency", "Comfort"'))


@unittest.skipUnless(build.ready(), "no jar yet: first run build.py with your own lsd.jxe")
class AllFive(unittest.TestCase):
    """The round individual, comfort, dynamic, auto, efficiency."""

    def play(self, *commands):
        answers = build.star(["state 2", "cluster on", *commands], key="key_all")
        asked = [int(l.split()[-1]) for part in answers for l in part if l.startswith("CAR")]
        return asked, [l.split(" ", 4)[4] for part in answers for l in part if l.startswith("DASH text 21 2 ")]

    def test_all_the_way_round(self):
        asked, shown = self.play("have dacie", "mode 4", *["press", WAIT] * 5)
        self.assertEqual(asked, [COMFORT, DYNAMIC, AUTO, EFFICIENCY, INDIVIDUAL])
        self.assertEqual(shown, ["Comfort", "Dynamic", "Auto", "Efficiency", "Individual"])

    def test_skips_what_the_car_does_not_have(self):
        for have, expected in (("daci", [AUTO, INDIVIDUAL]), ("dcie", [EFFICIENCY, INDIVIDUAL])):
            self.assertEqual(self.play(f"have {have}", "mode 1", *["press", WAIT] * 2)[0], expected)

    def test_quick_presses_ask_only_for_the_last(self):
        self.assertEqual(self.play("have dacie", "mode 1", "press", "press", WAIT)[0], [EFFICIENCY])

    def test_not_allowed(self):
        self.assertEqual(self.play("have dacie", "mode 1", "state 1", "press", WAIT), ([], []))


if __name__ == "__main__":
    unittest.main()
