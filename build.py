#!/usr/bin/env python3
"""Make star.jar from your own copy of the MMI's menu software.

    python3 build.py lsd.jxe             -> build/star.jar, the * key
    python3 build.py --letter lsd.jxe    -> the same, and the mode as a letter in the cluster
    python3 build.py --modes comfort,auto,dynamic lsd.jxe
                                         -> your own round, in your own order. Normally individual,comfort,dynamic;
                                            auto and efficiency can be added
    python3 build.py --letter --no-key lsd.jxe
                                         -> only the letter; the * key does what Audi made it do
    python3 build.py --message --no-key lsd.jxe
                                         -> only a short message when the mode changes; no letter, Audi's own * key
    python3 build.py --message lsd.jxe   -> our * key, and the same message after a change in the menu

The firmware is recognised by the checksum of lsd.jxe; the numbers per firmware are in trains.json.
Needs Python 3 and a JDK 8 (newer ones cannot make classes this old): set JAVA8_HOME, or have it in /usr/lib/jvm.
Everything in build/ except star.jar is made from Audi's software: never publish it.
"""
import argparse
import json
import os
import re
import shutil
import subprocess
import sys
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.insert(0, str(ROOT / "tools"))
from checksum import cksum  # noqa: E402

OUT = ROOT / "build"
CLASSES, JAR, TRAIN = OUT / "audi_classes.jar", OUT / "star.jar", OUT / "train.txt"
KEY = "de/audi/tghu/fwhmi/VirtualButtonMultiModelImpl"
# The key class starts the letter when Audi connects the keys. The key works without it.
START_LETTER = "try { stardrive.HeaderRow.start(); } catch (Throwable ignored) { }"
START_MESSAGE = "try { stardrive.ModeMessage.start(); } catch (Throwable ignored) { }"
# the choice in the Drive Select menu, the same in every known firmware
MODES = {"individual": 7, "comfort": 3, "dynamic": 5, "auto": 4, "efficiency": 2}
USUAL = ["individual", "comfort", "dynamic"]
# With --message and our * key: the key says which mode it showed itself, so the message does not repeat it
TELL = {"/*ASKED*/": "stardrive.ModeMessage.asked(ITEM[i]);", "/*NO_ANSWER*/": "stardrive.ModeMessage.noAnswer();"}
STAR, NO_KEY = 50, -1             # KeyEvent.KEY_JOKER1, or no key at all: then every key goes on to Audi
TRAINS = json.loads((ROOT / "trains.json").read_text())


def java() -> tuple:
    """The java program and the compiler of a JDK 8."""
    homes = [Path(os.environ["JAVA8_HOME"])] if "JAVA8_HOME" in os.environ else sorted(Path("/usr/lib/jvm").glob("*8*"))
    for home in homes:
        if (home / "lib/tools.jar").exists():
            return next(p for p in (home / "jre/bin/java", home / "bin/java") if p.exists()), home / "lib/tools.jar"
    sys.exit("no JDK 8 found: install one and set JAVA8_HOME")


def chosen(text: str) -> list:
    modes = [word.strip().lower() for word in text.split(",")]
    if len(modes) < 2 or len(set(modes)) != len(modes) or set(modes) - set(MODES):
        raise argparse.ArgumentTypeError(f"give two or more different modes out of: {', '.join(MODES)}")
    return modes


def with_round(train: dict, modes: list, key: int = STAR) -> dict:
    """The numbers of a train, with the round and the key for the key class."""
    return {**train, "STAR": key, "ITEMS": ", ".join(str(MODES[m]) for m in modes), "MODELS": ", ".join(str(train[m.upper()]) for m in modes),
            "NAMES": ", ".join(f'"{m.capitalize()}"' for m in modes)}


def ready() -> bool:
    return JAR.exists() and CLASSES.exists() and (OUT / "bench/StarBench.class").exists()


def compile_(name: str, sources: list, numbers: dict, path: list, *options, starts: str = "") -> None:
    copies, target = [OUT / "source" / source.name for source in sources], OUT / name
    copies[0].parent.mkdir(parents=True, exist_ok=True)
    for source, copy in zip(sources, copies):
        text = re.sub(r"@([A-Z]+)@", lambda m: str(numbers[m[1]]), source.read_text())
        for mark, call in TELL.items() if START_MESSAGE in starts and numbers.get("STAR") == STAR else ():
            text = text.replace(mark, call)
        copy.write_text(text.replace("/*LETTER*/", starts) if starts else text)
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir()
    program, tools = java()
    done = subprocess.run([program, "-cp", tools, "com.sun.tools.javac.Main", "-nowarn", "-encoding", "UTF-8", *options, "-d", target,
                           "-cp", os.pathsep.join(map(str, path)), *copies], capture_output=True, text=True)
    if done.returncode:
        sys.exit(done.stdout + done.stderr)


def main(jxe: Path, letter: bool, modes: list, star_key: bool = True, message: bool = False) -> None:
    java()
    known = cksum(jxe.read_bytes())
    train = next((name for name, t in TRAINS.items() if t["lsd.jxe"] == known), None)
    if not train:
        sys.exit(f"unknown lsd.jxe ({known}). Known firmware: {', '.join(TRAINS)}. See CONTRIBUTING.md to add yours.")
    print(f"firmware: {train}; tested {TRAINS[train]['tested']}")
    OUT.mkdir(exist_ok=True)
    JAR.unlink(missing_ok=True)
    subprocess.run([sys.executable, ROOT / "tools/j9_to_class.py", jxe, CLASSES], check=True)
    # what goes to the MMI in the oldest format, as its Java needs. "yours" goes in the jar; the others are for the tests
    numbers, old = TRAINS[train], ("-source", "1.3", "-target", "1.2")
    key = [ROOT / f"src/{KEY}.java"]
    compile_("letter", sorted(ROOT.glob("src/stardrive/*.java")), numbers, [CLASSES], *old)
    compile_("message", [ROOT / "src/message/ModeMessage.java"], numbers, [CLASSES], *old)
    yours = (START_LETTER if letter else "") + (START_MESSAGE if message else "")
    for name, its_round, starts, its_key in (("key", USUAL, "", STAR), ("key_letter", USUAL, START_LETTER, STAR), ("key_all", list(MODES), "", STAR),
                                             ("key_message", USUAL, START_MESSAGE, STAR), ("key_both", USUAL, START_LETTER + START_MESSAGE, STAR),
                                             ("no_key", USUAL, START_LETTER, NO_KEY), ("no_key_message", USUAL, START_MESSAGE, NO_KEY),
                                             ("no_key_both", USUAL, START_LETTER + START_MESSAGE, NO_KEY), ("yours", modes, yours, STAR if star_key else NO_KEY)):
        compile_(name, key, with_round(numbers, its_round, its_key), [OUT / "letter", OUT / "message", CLASSES], *old, starts=starts)
    compile_("bench", [ROOT / "bench/StarBench.java", ROOT / "bench/standins/SystemOutLogChannel.java"], numbers,
             [OUT / "key", OUT / "letter", CLASSES], "-XDignore.symbol.file")
    folders = [OUT / "yours", *([OUT / "letter"] if letter else []), *([OUT / "message"] if message else [])]
    made = {p.relative_to(folder).as_posix(): p for folder in folders for p in sorted(folder.rglob("*.class"))}
    if [name for name in made if name != KEY + ".class" and not name.startswith("stardrive/")]:
        sys.exit(f"unexpected classes: {list(made)}")
    with zipfile.ZipFile(JAR, "w", zipfile.ZIP_DEFLATED) as jar:
        for name, path in made.items():
            jar.writestr(zipfile.ZipInfo(name, (2010, 1, 1, 0, 0, 0)), path.read_bytes())  # the same jar every time
    TRAIN.write_text(train + "\n")
    print(f"made {JAR}: {', '.join(modes) if star_key else "Audi's own * key"}; {'with' if letter else 'without'} the letter{', with the message' if message else ''} ({cksum(JAR.read_bytes())})\nnow run: python3 tests/run.py")


def star(commands: list, ours: bool = True, letter: bool = False, key: str = "key", message: bool = False) -> list:
    """The test bench: Audi's own key and Drive Select code. Returns the answers to each command."""
    path = [*([OUT / ("key_letter" if letter and key == "key" else key)] if ours else []), *([OUT / "letter"] if letter else []), *([OUT / "message"] if message else []), OUT / "bench", CLASSES]
    done = subprocess.run([java()[0], "-Xint", "-noverify", "-cp", os.pathsep.join(map(str, path)), "StarBench"],
                          input="\n".join(commands) + "\n", capture_output=True, text=True, timeout=60)
    if done.returncode:
        raise RuntimeError(done.stderr)
    return [part.strip().split("\n") for part in done.stdout.split("END\n")[:-1]]


if __name__ == "__main__":
    ask = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ask.add_argument("--letter", action="store_true", help="also show the mode as a letter in the cluster")
    ask.add_argument("--message", action="store_true", help="show the mode briefly in the cluster when it changes, also in the menu")
    ask.add_argument("--no-key", action="store_true", help="leave the * key as it is (with --letter, --message or both)")
    ask.add_argument("--modes", type=chosen, metavar="A,B,...", help=f"out of: {', '.join(MODES)}")
    ask.add_argument("jxe", type=Path, metavar="lsd.jxe")
    given = ask.parse_args()
    if given.no_key and not (given.letter or given.message):
        ask.error("--no-key without --letter or --message would do nothing")
    if given.no_key and given.modes:
        ask.error("--modes is the round of the * key: leave it out with --no-key")
    main(given.jxe, given.letter, given.modes or USUAL, not given.no_key, given.message)
