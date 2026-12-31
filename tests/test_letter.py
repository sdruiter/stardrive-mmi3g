"""The Drive Select mode as a letter in the cluster's header row, with Audi's own cluster code. Only simulated.

Not covered (only the car can show it): whether your cluster draws it, and whether one letter fits.
"""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402

ICON = "\ue04e"   # what Audi's getCurrentPhoneIcon gives without a call; "TEL" stands for it where a test writes it
READY = ["have dacie", "state 2", "cluster on", "phone TEL", "nav NAV"]


def play(commands):
    return build.star(commands, letter=True)


def row(commands):
    """What was written in the two cells: [("1", "D"), ...]. 1 is the phone icon, 2 is NAV."""
    return [tuple(l.split(" ", 2)[1:]) for part in play(commands) for l in part if l.startswith("HEAD ")]


@unittest.skipUnless(build.ready(), "no jar yet: first run build.py with your own lsd.jxe")
class LetterTest(unittest.TestCase):
    def test_every_mode(self):
        for mode, name in ((1, "D"), (2, "A"), (3, "C"), (4, "I"), (6, "E")):
            with self.subTest(name):
                self.assertIn(("1", name), row(READY + [f"mode {mode}", "header", "wait 1300"]))

    def test_unknown_mode_keeps_the_phone(self):
        self.assertNotIn("1", [cell for cell, _ in row(READY + ["header", "wait 1300"])][2:])

    def test_race_mode_keeps_the_phone(self):
        self.assertEqual([t for c, t in row(READY + ["mode 7", "header", "wait 1300"]) if c == "1"], ["TEL"])

    def test_starts_by_itself_once(self):
        """The key class starts it when Audi connects the keys. NAV stays Audi's."""
        done = row(READY + ["mode 3", "car", "wait 19000"])
        self.assertEqual(done, [("1", "TEL"), ("2", "NAV")], "too early: the menus are still starting")
        done = row(READY + ["mode 3", "car", "wait 23500"])
        self.assertEqual(done, [("1", "TEL"), ("2", "NAV"), ("1", "C")])

    def test_star_key_works_when_the_letter_is_missing(self):
        answers = build.star(READY + ["mode 3", "press", "wait 1500"])
        self.assertIn("CAR setCharismaActiveProfile 1", answers[-1])

    def test_without_our_key_every_key_is_audis(self):
        """--no-key: the * key and all others do exactly what Audi's own class does, and the car is asked nothing."""
        keys = READY + ["mode 3"] + [f"press {k}" for k in (13, 14, 29, 34, 43, 48, 49, 50, 53, 54, 58, 60, 61, 62, 63)] + ["wait 1500"]
        ours = build.star(keys, letter=True, key="no_key")
        self.assertEqual(ours, build.star(keys, ours=False))
        self.assertIn("KEY keyPressed 50", [l for part in ours for l in part])
        self.assertFalse([l for part in ours for l in part if l.startswith("CAR")])

    def test_without_our_key_the_letter_follows_the_car(self):
        """It starts by itself, and a change from elsewhere, as with another button, shows."""
        answers = build.star(READY + ["mode 3", "car", "wait 22500", "mode 1", "wait 1300", "mode 6", "wait 1300"], letter=True, key="no_key")
        self.assertEqual([l.split(" ", 2)[2] for part in answers for l in part if l.startswith("HEAD 1 ")], ["TEL", "C", "D", "E"])

    def test_menus_queue_fails_for_a_while(self):
        done = row(READY + ["mode 3", "header", "noqueue", "busy 2500", "queue", "wait 1500"])
        self.assertIn(("1", "C"), done)

    def test_busy_menus_get_one_round_at_a_time(self):
        answers = play(READY + ["mode 3", "header", "wait 1300", "busy 3500"])
        self.assertEqual([l for l in answers[-1] if l.startswith("WAITING")], ["WAITING 1"])

    def test_a_lost_round_is_asked_again(self):
        done = row(READY + ["mode 3", "header", "wait 1300", "lose 1500", "mode 1", "wait 11500"])
        self.assertIn(("1", "D"), done)

    def test_20000_rounds(self):
        answers = play(READY + ["mode 3", "header", "wait 1100", "rounds 20000"])
        end = next(i for i, l in enumerate(answers[-1]) if l.startswith("ROUNDS"))   # after it the real timer adds its own round
        self.assertEqual([l for l in answers[-1][:end] if l.startswith("HEAD")], [], "only changes are sent")
        grown, queued = answers[-1][end].split()[1:]
        self.assertLess(int(grown), 100, "KB that stays in use")
        self.assertLessEqual(int(queued), 1)     # the real timer can ask for its own round meanwhile; never more than one waits

    def test_nothing_when_audi_does_not_let_us_in(self):
        self.assertEqual(row(READY + ["mode 3", "refuse", "header", "wait 2500"]), [("1", "TEL"), ("2", "NAV")])

    def test_star_key_the_mode_follows_the_car(self):
        """From comfort one press asks for dynamic; the header only follows when the car has answered."""
        done = row(READY + ["mode 3", "header", "wait 1300", "press", "wait 3000"])
        self.assertEqual([t for c, t in done if c == "1"], ["TEL", "C", "D"])
        silent = row(READY + ["mode 3", "header", "wait 1300", "silent on", "press", "wait 3000"])
        self.assertEqual([t for c, t in silent if c == "1"], ["TEL", "C"])

    def test_call_that_audi_does_not_send_on(self):
        """Until the cluster has shown the phone page, Audi writes the call icon but keeps the call state to itself."""
        done = row(READY + ["mode 3", "header", "wait 1300", "callstate 3", "phone CALL", "wait 2500"])
        self.assertEqual([t for c, t in done if c == "1"][-1], "CALL")
        done = row(READY + ["mode 3", "header", "wait 1300", "callstate 3", "wait 1300"])
        self.assertEqual([t for c, t in done if c == "1"], ["TEL", "C", ICON], "ours goes away")
        done = row(READY + ["mode 3", "header", "wait 1300", "callstate 3", "phone CALL", "wait 1300", "callstate 1", "phone TEL", "wait 1300"])
        self.assertEqual([t for c, t in done if c == "1"][-1], "C")

    def test_route_that_audi_does_not_send_on(self):
        done = row(READY + ["mode 3", "header", "wait 1300", "rgstate 6", "nav 14:32", "wait 2500"])
        self.assertEqual([t for c, t in done if c == "2"][-1], "14:32")

    def test_call_icon_that_the_cluster_refused(self):
        """Ours is still in the cell then, so it must be taken away."""
        done = row(READY + ["mode 3", "header", "wait 1300", "callstate 3", "fail", "phone CALL", "wait 1300"])
        self.assertNotEqual([t for c, t in done if c == "1"][-1], "C")

    def test_works_when_audi_wrote_the_row_before_us(self):
        """In the car our class starts after Audi's first messages. It must know what to give back."""
        done = row(["have dacie", "state 2", "cluster on", "mode 3", "header", "wait 1300"])
        self.assertIn(("1", "C"), done)

    def test_again_after_the_cluster_slept(self):
        done = row(READY + ["mode 3", "header", "wait 1300", "cluster off", "wait 1300", "cluster on", "wait 1300"])
        self.assertEqual([t for c, t in done if c == "1"].count("C"), 2)

    def test_without_the_option_nothing_is_written(self):
        answers = build.star(READY + ["mode 3", "car", "wait 23500"])
        self.assertEqual([l for part in answers for l in part if l.startswith("HEAD")], ["HEAD 1 TEL", "HEAD 2 NAV"])

    def test_old_format(self):
        found = sorted((build.OUT / "letter").rglob("*.class"))
        self.assertEqual([p.stem for p in found], ["HeaderDisplay$Cell", "HeaderDisplay", "HeaderRow", "ThroughDisplay"])
        for path in found:
            self.assertEqual(path.read_bytes()[4:8], b"\0\0\0\x2e", path.name)


if __name__ == "__main__":
    unittest.main()
