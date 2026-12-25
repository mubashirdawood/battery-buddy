# Battery Buddy

A cartoon battery that lives on your Windows desktop and changes mood with your charge.

![The six moods](preview.png)

## Install and run

```
pip install https://github.com/mubashirdawood/battery-buddy/archive/refs/heads/main.zip; python -m battery_buddy
```

Needs Windows and Python 3.9 or newer. You can close the terminal afterwards. Next time:

```
python -m battery_buddy
```

## What it does

| Charge | Mood |
|---|---|
| 81–100% | Star eyes, waving |
| 51–80% | Happy |
| 31–50% | Calm |
| 16–30% | Worried |
| 0–15% | Sleepy |
| Charger in | Big grin and a lightning bolt |

- The colour inside rises and falls with your real battery.
- Says "Charge me!" at 20% and "You can unplug me" at 80% while charging.
- Drag it anywhere. Right-click to resize, start with Windows, preview all moods or quit.
- Nothing is collected or sent anywhere.

## Options

```
python -m battery_buddy --demo             # cycle through every mood
python -m battery_buddy --level 8          # pretend the battery is at 8%
```

Quit the one already running first: only one runs at a time.

To remove it: untick **Start with Windows**, quit, then `pip uninstall battery-buddy`.

## Licence

MIT
