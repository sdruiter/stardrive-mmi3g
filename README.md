# StarDrive

**Turns the `*` key on the steering wheel into an Audi Drive Select button, on MMI 3G+.**

Each press moves one step: individual, comfort, dynamic, and round again, or [your own choice of modes](#options). The name shows briefly in the cluster. One second after the last press
the car gets a single request, so you can skip a mode without driving through it. All other keys keep working as before.

| Firmware | Status |
|---|---|
| `HN+R_EU_AU_P0612` | The key works in one car: Audi S6 C7 (2013), MMI 3G+ 9411. There it is part of a larger jar; the jar from this project itself has only been tested on a computer. |
| `HN+R_EU_AU_K0942_4` | Works in one car: Audi A6 C7 Avant (photo and report from its owner, December 2026), with the letter and the efficiency mode. The owner added the jar to their own modified MMI, so **the start script from this project has not been tried in a car** on this version. |

Other firmware is refused, until someone [adds it](CONTRIBUTING.md).

> **Warning.** This changes the start script of the MMI's menus. A mistake can leave you without a working MMI. There is no installer here on purpose:
> only go on if you have a full, checked backup, can get into your MMI without its menus, and understand every step. At your own risk.
> Not connected to or approved by Audi. This project contains none of Audi's software: you use the files from your own car.

## Make it
You need Python 3, a JDK 8 (newer ones cannot make classes this old), and `lsd.jxe` and the original `lsd.sh` from your own MMI (`/lsd`).

```sh
export JAVA8_HOME=/path/to/jdk8
python3 build.py /path/to/lsd.jxe       # build/star.jar
python3 patch_lsd.py /path/to/lsd.sh    # build/lsd.sh
python3 tests/run.py                    # two to three minutes
```

## Options
| Option | What it does | Tried in a car |
|---|---|---|
| none | round: individual, comfort, dynamic | yes, this code |
| `--modes comfort,auto,dynamic,efficiency` | your own modes in your own order, two or more of `individual`, `comfort`, `dynamic`, `auto`, `efficiency` | efficiency: yes (K0942_4). `auto`: computer only |
| `--letter` | also keeps the mode in the cluster's header row, as one letter | yes, the same code |
| `--letter --no-key` | only the letter: the `*` key keeps doing what you had set it to | computer only |
| `--message` | the `*` key, and its short message also after a change in the menu | computer only |
| `--message --no-key` | only a short message when the mode changes, such as "Audi Drive Select Dynamic". The phone icon stays | computer only |

For example: `python3 build.py --letter --modes individual,comfort,dynamic,auto,efficiency /path/to/lsd.jxe`

**`--modes`**: a mode your car does not have is skipped. From a mode that is not in your round, the first press gives the first one of your list.

**`--no-key`**: for a car that already has its own Drive Select button, for example on another steering wheel. Choose `--letter`, `--message`, or both.
They show what the MMI knows, so they follow such a button if the car tells the MMI about the change. We expect that, but nobody has tried it with such a button yet. Not together with `--modes`.

**`--message`**: the message that the `*` key gives, but after every change, also one in the menu. The cluster takes it away again after a moment. Nothing shows for the
mode at start-up, and it can come up to a second late, because it looks twice per second. With our `*` key it stays quiet for the mode that the key has just shown.

**`--letter`**: `E` efficiency, `C` comfort, `A` auto, `D` dynamic, `I` individual. It takes the place of the phone icon; during a call the icon comes back.
It follows the car, so it is also right after a change in the menu. It starts about 20 seconds after the menus. This part goes deeper than the key:
it stands between Audi's menus and the cluster and looks once per second. Three letters became `...` on the one cluster we know, and other clusters may differ.

Both programs only accept files with a known checksum. An `lsd.sh` that an unknown project already changed is refused.
Projects that use the same [start_script.py](start_script.py) can be on the MMI together, in any order. Each has its own jar, switch and fallback.
So always give `patch_lsd.py` the `lsd.sh` that is on the MMI **now**.
The tests run Audi's own key and Drive Select code from your `lsd.jxe` with a simulated car behind it.

## What has to be on the MMI
The place is `/mnt/efs-system/lsd`, which the MMI also shows as `/lsd`. It is read-only until you remount it.

1. Check unit, firmware, free space and the checksum of the `lsd.sh` that is there. Keep that file, also outside the car.
2. Copy `star.jar` and check it with `cksum`.
3. Copy our `lsd.sh` next to the old one under another name, check it, make it executable, and only then rename it to `lsd.sh`.
4. Last, make the switch: a file `star.on` with something in it. Make the storage read-only again and restart the MMI.
5. Works, menus and all other keys too? Then make `star.ok`. **Without it Audi's own menus come back after two starts.**

To remove it: `python3 patch_lsd.py --remove lsd.sh` makes an `lsd.sh` without the `*` key, and leaves a sister project alone. Put that one on the MMI first, then delete `star.on`, `star.ok`, `star.try1`, `star.try2` and `star.jar`.
The two starts help against a bad jar. They do not help against a damaged `lsd.sh`.

## How it works
There is no coding and no CAN message of our own. The menu software already has a model behind the Drive Select menu, and we make the same call as a
choice in that menu. Audi's code then asks the car, or refuses.

- Keys that work on every screen pass through one small class, `VirtualButtonMultiModelImpl`. Our version sits in front of Audi's on the
  `-Xbootclasspath` line and passes on every key, except key code 50 (`KEY_JOKER1`, the `*` key). `lsd.jxe` is not changed.
- If the MMI says that the mode may not change now, nothing happens. No answer from the car within 3 seconds gives "Not changed".
- With `--letter`, the classes in [src/stardrive](src/stardrive) are in the jar too, with `--message` the one in [src/message](src/message). Without the option they are not.
- The `*` key can no longer be used for what you had set it to in the MMI, unless you build with `--no-key`.

## Sister project
[Sonderlack](https://github.com/sdruiter/sonderlack-mmi3g) puts your own car, in colour, in Drive Select and the CAR menu. The two are made to be on the MMI together, in any order.
Both on one MMI has only been tested on a computer so far.

## Help
Tried it? Please [tell us](../../issues/new/choose), also if it did not work. MIT licence.
