#!/usr/bin/env python3
"""Make star.jar from your own copy of the MMI's menu software.

    python3 build.py lsd.jxe       -> build/star.jar

The firmware is recognised by the checksum of lsd.jxe; the numbers per firmware are in trains.json.
Needs Python 3 and a JDK 8 (newer ones cannot make classes this old): set JAVA8_HOME, or have it in /usr/lib/jvm.
Everything in build/ except star.jar is made from Audi's software: never publish it.
"""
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
TRAINS = json.loads((ROOT / "trains.json").read_text())


def java() -> tuple:
    """The java program and the compiler of a JDK 8."""
    homes = [Path(os.environ["JAVA8_HOME"])] if "JAVA8_HOME" in os.environ else sorted(Path("/usr/lib/jvm").glob("*8*"))
    for home in homes:
        if (home / "lib/tools.jar").exists():
            return next(p for p in (home / "jre/bin/java", home / "bin/java") if p.exists()), home / "lib/tools.jar"
    sys.exit("no JDK 8 found: install one and set JAVA8_HOME")


def ready() -> bool:
    return JAR.exists() and CLASSES.exists() and (OUT / "bench/StarBench.class").exists()


def compile_(name: str, sources: list, numbers: dict, path: list, *options) -> None:
    copies, target = [OUT / "source" / source.name for source in sources], OUT / name
    copies[0].parent.mkdir(parents=True, exist_ok=True)
    for source, copy in zip(sources, copies):
        copy.write_text(re.sub(r"@([A-Z]+)@", lambda m: str(numbers[m[1]]), source.read_text()))
    shutil.rmtree(target, ignore_errors=True)
    target.mkdir()
    program, tools = java()
    done = subprocess.run([program, "-cp", tools, "com.sun.tools.javac.Main", "-nowarn", "-encoding", "UTF-8", *options, "-d", target,
                           "-cp", os.pathsep.join(map(str, path)), *copies], capture_output=True, text=True)
    if done.returncode:
        sys.exit(done.stdout + done.stderr)


def main(jxe: Path) -> None:
    java()
    known = cksum(jxe.read_bytes())
    train = next((name for name, t in TRAINS.items() if t["lsd.jxe"] == known), None)
    if not train:
        sys.exit(f"unknown lsd.jxe ({known}). Known firmware: {', '.join(TRAINS)}. See CONTRIBUTING.md to add yours.")
    print(f"firmware: {train}; tested {TRAINS[train]['tested']}")
    OUT.mkdir(exist_ok=True)
    JAR.unlink(missing_ok=True)
    subprocess.run([sys.executable, ROOT / "tools/j9_to_class.py", jxe, CLASSES], check=True)
    # the oldest format, as the MMI's Java needs
    compile_("key", [ROOT / f"src/{KEY}.java"], TRAINS[train], [CLASSES], "-source", "1.3", "-target", "1.2")
    compile_("bench", [ROOT / "bench/StarBench.java", ROOT / "bench/standins/SystemOutLogChannel.java"], TRAINS[train], [OUT / "key", CLASSES], "-XDignore.symbol.file")
    made = [str(p.relative_to(OUT / "key")) for p in (OUT / "key").rglob("*.class")]
    if made != [KEY + ".class"]:
        sys.exit(f"unexpected classes: {made}")
    with zipfile.ZipFile(JAR, "w", zipfile.ZIP_DEFLATED) as jar:
        info = zipfile.ZipInfo(KEY + ".class", (2010, 1, 1, 0, 0, 0))  # the same jar every time
        jar.writestr(info, (OUT / "key" / f"{KEY}.class").read_bytes())
    TRAIN.write_text(train + "\n")
    print(f"made {JAR} ({cksum(JAR.read_bytes())})\nnow run: python3 -m unittest discover tests")


def star(commands: list, ours: bool = True) -> list:
    """The test bench: Audi's own key and Drive Select code. Returns the answers to each command."""
    path = [*([OUT / "key"] if ours else []), OUT / "bench", CLASSES]
    done = subprocess.run([java()[0], "-Xint", "-noverify", "-cp", os.pathsep.join(map(str, path)), "StarBench"],
                          input="\n".join(commands) + "\n", capture_output=True, text=True, timeout=60)
    if done.returncode:
        raise RuntimeError(done.stderr)
    return [part.strip().split("\n") for part in done.stdout.split("END\n")[:-1]]


if __name__ == "__main__":
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    main(Path(sys.argv[1]))
