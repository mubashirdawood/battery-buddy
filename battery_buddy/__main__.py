import argparse
import functools
import os
import random
import subprocess
import sys
from pathlib import Path

from . import art

SIZES = {"Tiny": 26, "Small": 34, "Medium": 56}
DEMO = [(92, False), (66, False), (42, False), (23, False), (8, False), (55, True)]


def reminder(percent, plugged):
    if percent is None:
        return ""
    if not plugged and percent <= 20:
        return "Charge me!"
    if plugged and percent >= 80:
        return "You can unplug me"
    return ""


def startup_file():
    return Path(os.environ["APPDATA"]) / "Microsoft/Windows/Start Menu/Programs/Startup/battery-buddy.cmd"


def pythonw():
    candidate = Path(sys.executable).with_name("pythonw.exe")
    return str(candidate if candidate.exists() else sys.executable)


def launch_line():
    # run from the folder that holds the package, so it works with or without pip
    return f'@start "" /d "{Path(__file__).resolve().parent.parent}" "{pythonw()}" -m battery_buddy\n'


def walk(x, direction, step, low, high):
    """Move sideways and turn round at either edge."""
    x += direction * step
    if x <= low:
        return low, 1
    if x >= high:
        return high, -1
    return x, direction


def run(args):
    import tkinter as tk
    from . import windows

    if windows.already_running():
        return
    scale = windows.screen_scale()
    root = tk.Tk()
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    size = tk.IntVar(value=SIZES["Small"])
    autostart = tk.BooleanVar(value=startup_file().exists())
    walking = tk.BooleanVar(value=True)
    state = {"frame": 0, "percent": None, "plugged": False, "last": "", "hide_bubble": 0,
             "demo": args.demo, "held": False, "direction": -1, "rest": 0, "x": 0.0, "y": 0}

    bubble = tk.Toplevel(root)
    bubble.overrideredirect(True)
    bubble.attributes("-topmost", True)
    words = tk.Label(bubble, bg="white", fg=art.INK, font=("Segoe UI", 9, "bold"), padx=8, pady=3,
                     highlightthickness=1, highlightbackground=art.INK)
    words.pack()
    bubble.withdraw()

    def dimensions():
        width = round(size.get() * scale)
        return width, round(width * art.H / art.W)

    def move():
        width, height = dimensions()
        root.geometry(f"{width}x{height}+{round(state['x'])}+{state['y']}")

    def floor():
        """Stand on the taskbar, near the right-hand side."""
        left, top, right, bottom = windows.work_area()
        width, height = dimensions()
        state["x"], state["y"] = float(right - width - 40), bottom - height
        move()

    floor()
    root.update_idletasks()
    handle = windows.make_see_through(root)

    @functools.lru_cache(maxsize=256)
    def picture(percent, plugged, frame, width, moving, facing):
        return art.draw(percent, plugged, frame, width, moving, facing)

    def tick():
        frame = state["frame"]
        if state["demo"]:
            percent, plugged = DEMO[(frame // 45) % len(DEMO)]
        elif args.level is not None:
            percent, plugged = args.level, args.plugged
        elif frame % 30 == 0:
            percent, plugged = windows.battery()
        else:
            percent, plugged = state["percent"], state["plugged"]
        state["percent"], state["plugged"] = percent, plugged
        width, height = dimensions()
        # it stops for a breather now and then, and sits still when nearly empty
        if state["rest"] == 0 and random.random() < 0.008:
            state["rest"] = random.randint(20, 60)
        state["rest"] = max(0, state["rest"] - 1)
        tired = percent is not None and percent <= 15 and not plugged
        moving = walking.get() and not (state["held"] or state["rest"] or tired)
        if moving:
            left, _, right, _ = windows.work_area()
            state["x"], state["direction"] = walk(state["x"], state["direction"], 1.4 * scale, left, right - width)
            move()
        cycle = 360  # covers the blink and step cycles, so cached pictures are reused
        windows.show(handle, picture(percent, plugged, frame % cycle, width, moving, state["direction"]))

        due = reminder(percent, plugged)
        if due != state["last"]:  # say it once each time the condition starts
            state.update(last=due, hide_bubble=frame + 100 if due else 0)
            words.config(text=due)
        if frame < state["hide_bubble"]:
            bubble.update_idletasks()
            x = round(state["x"]) + width // 2 - bubble.winfo_reqwidth() // 2
            left, _, right, _ = windows.work_area()
            bubble.geometry(f"+{max(left, min(x, right - bubble.winfo_reqwidth()))}+{state['y'] - bubble.winfo_reqheight() - 4}")
            bubble.deiconify()
        else:
            bubble.withdraw()
        state["frame"] = frame + 1
        root.after(70, tick)

    def press(event):
        state["held"] = True
        state["grab"] = (event.x_root - root.winfo_x(), event.y_root - root.winfo_y())

    def drag(event):
        dx, dy = state["grab"]
        state["x"], state["y"] = float(event.x_root - dx), event.y_root - dy
        move()

    def release(_event):
        state["held"] = False  # it carries on walking from wherever it was dropped

    def toggle_autostart():
        if autostart.get():
            startup_file().write_text(launch_line(), encoding="utf-8")
        else:
            startup_file().unlink(missing_ok=True)

    def popup(event):
        state["held"] = True
        try:
            menu.tk_popup(event.x_root, event.y_root)
        finally:
            state["held"] = False

    menu = tk.Menu(root, tearoff=False)
    for name, logical in SIZES.items():
        menu.add_radiobutton(label=name, variable=size, value=logical, command=floor)
    menu.add_separator()
    menu.add_checkbutton(label="Walk around", variable=walking)
    menu.add_checkbutton(label="Start with Windows", variable=autostart, command=toggle_autostart)
    menu.add_command(label="Show all moods", command=lambda: state.update(demo=not state["demo"]))
    menu.add_separator()
    menu.add_command(label="Quit (or double-click me)", command=root.destroy)
    root.bind("<ButtonPress-1>", press)
    root.bind("<B1-Motion>", drag)
    root.bind("<ButtonRelease-1>", release)
    root.bind("<Double-Button-1>", lambda _e: root.destroy())
    root.bind("<Button-3>", popup)
    tick()
    root.mainloop()


def main(argv=None):
    parser = argparse.ArgumentParser(prog="battery-buddy", description="A cartoon battery that lives on your desktop.")
    parser.add_argument("--demo", action="store_true", help="cycle through every mood")
    parser.add_argument("--level", type=int, help="pretend the battery is at this percentage")
    parser.add_argument("--plugged", action="store_true", help="with --level: pretend the charger is in")
    parser.add_argument("--sheet", metavar="FILE", help="save a picture of every mood and exit")
    parser.add_argument("--here", action="store_true", help="stay attached to this terminal")
    args = parser.parse_args(argv)
    if args.sheet:
        return art.sheet(args.sheet)
    if sys.platform != "win32":
        sys.exit("Battery Buddy works on Windows only.")
    if not args.here and Path(sys.executable).name.lower() != "pythonw.exe":
        # hand over to a windowless process so the terminal can be closed
        subprocess.Popen([pythonw(), "-m", "battery_buddy", "--here", *(argv or sys.argv[1:])],
                         cwd=Path(__file__).resolve().parent.parent, creationflags=0x00000008 | 0x00000200)
        print("Battery Buddy is on your desktop. Double-click it to make it disappear; right-click for options.")
        return
    run(args)


if __name__ == "__main__":
    main()
