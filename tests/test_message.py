"""The short message when the mode changes (build.py --message --no-key). Only simulated."""
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import build  # noqa: E402

READY = ["have dacie", "state 2", "cluster on", "phone TEL", "nav NAV"]
STARTED = "wait 21500"     # it starts 20 seconds after the keys are connected
SEEN = "wait 1200"


def play(commands, key="no_key_message", letter=False):
    return build.star(READY + commands, key=key, message=True, letter=letter)


def shown(answers) -> list:
    """The names in the short message, in order."""
    return [l.split(" ", 4)[4] for part in answers for l in part if l.startswith("DASH text 21 2 ")]


@unittest.skipUnless(build.ready(), "no jar yet: first run build.py with your own lsd.jxe")
class MessageTest(unittest.TestCase):
    def test_every_change_shows_once_and_the_header_stays_audis(self):
        answers = play(["mode 3", "car", STARTED, "mode 1", SEEN, SEEN, "mode 2", SEEN, "mode 4", SEEN, "mode 6", SEEN, "mode 3", SEEN])
        self.assertEqual(shown(answers), ["Dynamic", "Auto", "Individual", "Efficiency", "Comfort"])
        self.assertEqual([l for part in answers for l in part if l.startswith("HEAD")], ["HEAD 1 TEL", "HEAD 2 NAV"])
        self.assertFalse([l for part in answers for l in part if l.startswith("CAR")], "the car is asked nothing")

    def test_nothing_at_start_up(self):
        """Not for the first mode, also when the car reports it late, and not before the menus had time to start."""
        self.assertEqual(shown(play(["car", STARTED, "mode 3", SEEN])), [])
        self.assertEqual(shown(play(["mode 3", "car", "wait 5000", "mode 1", "wait 10000"])), [])

    def test_nothing_while_the_cluster_sleeps_nor_afterwards(self):
        self.assertEqual(shown(play(["mode 3", "car", STARTED, "cluster off", "mode 1", SEEN, "cluster on", SEEN])), [])

    def test_race_shows_nothing(self):
        self.assertEqual(shown(play(["mode 3", "car", STARTED, "mode 7", SEEN, "mode 1", SEEN])), ["Dynamic"])

    def test_menus_queue_fails_for_a_while(self):
        self.assertEqual(shown(play(["mode 3", "car", STARTED, "noqueue", "mode 1", "busy 2500", "queue", SEEN])), ["Dynamic"])

    def test_keys_are_audis(self):
        keys = READY + ["mode 3"] + [f"press {k}" for k in (13, 14, 29, 34, 43, 48, 49, 50, 53, 54, 58, 60, 61, 62, 63)] + ["wait 1500"]
        self.assertEqual(build.star(keys, key="no_key_message", message=True), build.star(keys, ours=False))

    def test_together_with_the_letter(self):
        answers = play(["mode 3", "car", "wait 22500", "mode 1", "wait 1500"], "no_key_both", True)
        self.assertEqual(shown(answers), ["Dynamic"])
        self.assertEqual([l for part in answers for l in part if l.startswith("HEAD 1")], ["HEAD 1 TEL", "HEAD 1 C", "HEAD 1 D"])
