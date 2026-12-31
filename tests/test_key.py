"""The * key as a Drive Select key: Audi's own key and Drive Select code with our class. Only simulated.

Not covered (only the car can show it): that * arrives as key 50 on this car, that the car accepts the mode while driving,
what CarPlay does, the MMI's own Java, start-up. The bench skips the constructor of Audi's Drive Select class.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build as bench  # noqa: E402

READY = ["have dacie", "state 2", "mode 2"]      # five modes, changing allowed, now auto
WAIT = "wait 1300"                               # longer than the second after the last press
DYNAMIC, AUTO, COMFORT, INDIVIDUAL, EFFICIENCY = 1, 2, 3, 4, 6


def asked(answers) -> list:
    return [int(line.split()[-1]) for part in answers for line in part if line.startswith("CAR")]


def lines(answers, text) -> list:
    return [line for part in answers for line in part if text in line]


@unittest.skipUnless(bench.ready(), "no jar yet: first run build.py with your own lsd.jxe")
class StarTest(unittest.TestCase):
    def test_audis_own_key_does_not_touch_drive_select(self):
        answers = bench.star(READY + ["press"], ours=False)
        self.assertEqual(asked(answers), [])
        self.assertEqual(answers[-1][:3], ["KEY keyPressed 50", "KEY keyTyped 50", "KEY keyReleased 50"])

    def test_slow_presses_go_round_the_three_modes(self):
        self.assertEqual(asked(bench.star(READY + ["press", WAIT] * 5)), [INDIVIDUAL, COMFORT, DYNAMIC, INDIVIDUAL, COMFORT])

    def test_two_quick_presses_from_comfort_never_ask_for_dynamic(self):
        for pause in ([], ["wait 500"]):
            answers = bench.star(["have dacie", "state 2", "mode 3", "press", *pause, "press", WAIT])
            self.assertEqual(asked(answers), [INDIVIDUAL])

    def test_the_wait_starts_again_at_every_press(self):
        answers = bench.star(READY + ["press", "wait 700", "press", "wait 700", "press", "wait 700", WAIT])
        self.assertEqual([asked([part]) for part in answers[3:]], [[], [], [], [], [], [], [DYNAMIC]])

    def test_back_where_it_was_asks_nothing(self):
        self.assertEqual(asked(bench.star(["have dacie", "state 2", "mode 4", "press", "press", "press", WAIT])), [])

    def test_first_press_from_another_mode_gives_individual(self):
        for mode in (AUTO, EFFICIENCY):
            self.assertEqual(asked(bench.star(["have dacie", "state 2", f"mode {mode}", "press", WAIT])), [INDIVIDUAL])

    def test_radio_media_and_navigation_do_not_get_the_star_key(self):
        self.assertFalse([l for part in bench.star(READY + ["press"]) for l in part if l.startswith("KEY")])

    def test_other_keys_as_audi(self):
        keys = [f"press {k}" for k in (13, 14, 29, 43, 48, 49, 53, 54, 58, 60, 61, 62, 63)]
        self.assertEqual(bench.star(READY + keys), bench.star(READY + keys, ours=False))

    def test_skips_modes_the_car_does_not_have(self):
        self.assertEqual(asked(bench.star(["have dac", "state 2", "mode 1", "press", WAIT])), [COMFORT])

    def test_nothing_when_changing_is_not_allowed(self):
        for state in (0, 1):
            self.assertEqual(asked(bench.star(["have dacie", f"state {state}", "mode 2", "press", "press", WAIT])), [])

    def test_not_allowed_any_more_after_the_wait(self):
        answers = bench.star(READY + ["cluster on", "press", "state 1", WAIT])
        self.assertEqual(asked(answers), [])
        self.assertIn("DASH text 21 2 Not changed", answers[-1])

    def test_nothing_before_the_mode_is_known_or_with_one_mode(self):
        self.assertEqual(asked(bench.star(["have dacie", "state 2", "press", WAIT])), [])
        self.assertEqual(asked(bench.star(["have a", "state 2", "mode 2", "press", WAIT])), [])

    def test_a_change_in_the_menu_or_by_the_car_wins(self):
        self.assertEqual(asked(bench.star(READY + ["press", "mode 3", WAIT])), [])
        self.assertEqual(asked(bench.star(READY + ["press", "mode 3", "press", WAIT])), [DYNAMIC])

    def test_too_late_does_nothing(self):
        self.assertEqual(asked(bench.star(READY + ["press", "busy 3500"])), [])

    def test_no_wrong_message_while_the_car_takes_its_time(self):
        """The mistake of version 1, seen in the car: "not changed" while the car did change."""
        for late in (0, 300, 2000):
            answers = bench.star(READY + ["cluster on", f"late {late}", "press", WAIT, "wait 4500"])
            self.assertEqual(asked(answers), [INDIVIDUAL])
            self.assertFalse(lines(answers, "Not changed"), late)

    def test_car_never_answers(self):
        answers = bench.star(READY + ["cluster on", "silent on", "press", WAIT, "wait 3500", "silent off", "press", WAIT, "wait 3500"])
        self.assertEqual(asked(answers), [INDIVIDUAL, INDIVIDUAL])
        self.assertEqual(lines(answers[:8], "Not changed"), ["DASH text 21 2 Not changed"])
        self.assertFalse(lines(answers[8:], "Not changed"))

    def test_pressed_again_before_the_car_has_answered(self):
        """Counts on from the mode the car was asked for, and the late answer does not cancel the new choice."""
        start = ["have dacie", "state 2", "mode 4", "late 600", "press", "wait 1100", "press"]
        self.assertEqual(asked(bench.star(start + ["wait 2500"])), [COMFORT, DYNAMIC])
        self.assertEqual(asked(bench.star(start + ["press", "wait 2500"])), [COMFORT, INDIVIDUAL])

    def test_error_from_the_car_does_not_stop_the_keys(self):
        answers = bench.star(READY + ["cluster on", "dead on", "press", WAIT, "press 49", "wait 3500", "dead off", "press", WAIT])
        self.assertEqual(asked(answers), [INDIVIDUAL, INDIVIDUAL])
        self.assertIn("KEY keyTyped 49", answers[7])
        self.assertIn("DASH text 21 2 Not changed", answers[8])

    def test_cluster_shows_the_choice_at_once_and_clears_it(self):
        answers = bench.star(READY + ["cluster on", "press", "press", "press", WAIT, "wait 6000"])
        shown = [[l for l in part if l.startswith(("DASH text 21 1", "DASH text 21 2", "DASH frame"))] for part in answers[4:]]
        for part, name in zip(shown, ("Individual", "Comfort", "Dynamic")):
            self.assertEqual(part, ["DASH text 21 1 Audi Drive Select", f"DASH text 21 2 {name}", "DASH frame 21 19"])
        self.assertEqual(shown[3:], [[], ["DASH frame 21 0"]])
        self.assertEqual(asked(answers), [DYNAMIC])

    def test_nothing_in_the_cluster_when_it_may_not_change_or_sleeps(self):
        for commands in (["cluster on", "state 1", "press", WAIT], ["press", WAIT]):
            answers = bench.star(READY + commands)
            self.assertFalse([l for part in answers for l in part if l.startswith("DASH")], commands)

    def test_same_shape_as_audis_class(self):
        import zipfile
        name = "de/audi/tghu/fwhmi/VirtualButtonMultiModelImpl.class"
        ours = (bench.OUT / "key" / name).read_bytes()
        self.assertEqual(ours[4:8], b"\0\0\0\x2e")       # version 46, as the MMI's Java needs
        with zipfile.ZipFile(bench.CLASSES) as z:
            audi = z.read(name)
        for word in (b"addModel", b"getModelID", b"setModel", b"keyCode", b"models", b"connected", b"disconnecting", b"notifyChange"):
            self.assertIn(word, audi)
            self.assertIn(word, ours)


if __name__ == "__main__":
    unittest.main()
