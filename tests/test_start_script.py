"""The change in lsd.sh, with a made-up start script and a simulated MMI, in every shell found here."""
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import patch_lsd  # noqa: E402
import start_script  # noqa: E402
from checksum import cksum  # noqa: E402

SHELLS = [s for s in ("ksh", "ksh93", "mksh", "pdksh", "sh", "bash") if shutil.which(s)]
MADE_UP = b"""#!/bin/ksh
BOOTCLASSPATH=-Xbootclasspath
BOOTCLASSPATH="$BOOTCLASSPATH:/lsd/lsd.jxe"
echo "$BOOTCLASSPATH"
"""
AUDI, STAR = "-Xbootclasspath:/lsd/lsd.jxe", "-Xbootclasspath:/lsd/star.jar:/lsd/lsd.jxe"
PAINT, BOTH = "-Xbootclasspath:/lsd/paint.jar:/lsd/lsd.jxe", "-Xbootclasspath:/lsd/star.jar:/lsd/paint.jar:/lsd/lsd.jxe"


class StartScript(unittest.TestCase):
    def start(self, shell, lsd, projects=("STARKEY",)):
        script = lsd.parent / "lsd.sh"
        script.write_text(start_script.make(MADE_UP, projects).decode().replace("/lsd/star.", f"{lsd}/star.").replace("/lsd/paint.", f"{lsd}/paint.").replace("mount -u", ": mount -u"))
        return subprocess.run([shell, str(script)], capture_output=True, text=True).stdout.strip().replace(str(lsd), "/lsd")

    def each(self, *files):
        for shell in SHELLS:
            with self.subTest(shell), tempfile.TemporaryDirectory() as tmp:
                lsd = Path(tmp) / "lsd"
                lsd.mkdir()
                for name in files:
                    (lsd / name).write_text("x\n")
                yield shell, lsd

    def test_off_until_the_switch_is_there(self):
        for shell, lsd in self.each("star.jar"):
            self.assertEqual(self.start(shell, lsd), AUDI)

    def test_two_starts_and_then_audis_menus(self):
        for shell, lsd in self.each("star.jar", "star.on"):
            self.assertEqual([self.start(shell, lsd) for _ in range(4)], [STAR, STAR, AUDI, AUDI])

    def test_stays_on_after_confirming(self):
        for shell, lsd in self.each("star.jar", "star.on", "star.ok"):
            self.assertEqual([self.start(shell, lsd) for _ in range(3)], [STAR] * 3)
            self.assertFalse(list(lsd.glob("star.try*")))

    def test_no_or_empty_jar(self):
        for shell, lsd in self.each("star.on"):
            self.assertEqual(self.start(shell, lsd), AUDI)
            (lsd / "star.jar").write_text("")
            self.assertEqual(self.start(shell, lsd), AUDI)

    def test_cannot_count(self):
        for shell, lsd in self.each("star.jar", "star.on"):
            lsd.chmod(0o555)
            try:
                self.assertEqual(self.start(shell, lsd), AUDI)
            finally:
                lsd.chmod(0o755)

    def test_refuses_an_unknown_script(self):
        for wrong in (b"echo\n", MADE_UP + MADE_UP, MADE_UP.replace(b"\n", b"\r\n")):
            self.assertRaises(ValueError, patch_lsd.patch, wrong)

    def test_two_projects_together(self):
        both = tuple(start_script.PROJECTS)
        for shell, lsd in self.each("star.jar", "star.on", "star.ok", "paint.jar", "paint.on", "paint.ok"):
            self.assertEqual(self.start(shell, lsd, both), BOTH)

    def test_a_bad_jar_does_not_take_the_other_one_along(self):
        both = tuple(start_script.PROJECTS)
        for shell, lsd in self.each("star.jar", "star.on", "star.ok", "paint.jar", "paint.on"):
            self.assertEqual([self.start(shell, lsd, both) for _ in range(3)], [BOTH, BOTH, STAR])
        for shell, lsd in self.each("star.jar", "star.on", "paint.jar", "paint.on", "paint.ok"):
            self.assertEqual([self.start(shell, lsd, both) for _ in range(3)], [BOTH, BOTH, PAINT])

    def test_the_order_of_installing_does_not_matter(self):
        paint_first = patch_lsd.patch(start_script.make(MADE_UP, ["SONDERLACK"]))[0]
        self.assertEqual(paint_first, start_script.make(MADE_UP, ["SONDERLACK", "STARKEY"]))
        self.assertEqual(start_script.split(paint_first), (MADE_UP, ["STARKEY", "SONDERLACK"]))

    def test_twice_is_the_same(self):
        once = patch_lsd.patch(MADE_UP)[0]
        self.assertEqual(patch_lsd.patch(once)[0], once)

    def test_remove(self):
        self.assertEqual(patch_lsd.patch(patch_lsd.patch(MADE_UP)[0], remove=True)[0], MADE_UP)
        both = start_script.make(MADE_UP, start_script.PROJECTS)
        self.assertEqual(patch_lsd.patch(both, remove=True)[0], start_script.make(MADE_UP, ["SONDERLACK"]))

    def test_refuses_a_damaged_or_foreign_change(self):
        good = start_script.make(MADE_UP, start_script.PROJECTS)
        for wrong in (good.replace(b"paint.try2", b"paint.try3", 1), good.replace(b"$PAINTJAR\n", b"\n"), good + start_script.block("STARKEY"),
                      MADE_UP.replace(b"BOOT", b"## S6COLOUR begin\n## S6COLOUR end\nBOOT", 1), good.replace(b"$STARJAR$PAINTJAR", b"$PAINTJAR$STARJAR")):
            self.assertRaises(ValueError, patch_lsd.patch, wrong)

    def test_checksum(self):
        self.assertEqual(cksum(b"123456789"), "930766865 9")
        self.assertEqual(cksum(b""), "4294967295 0")


if __name__ == "__main__":
    unittest.main()
