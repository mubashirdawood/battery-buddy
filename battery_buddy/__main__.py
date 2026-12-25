import argparse
import os
import subprocess
import sys
from pathlib import Path

from . import art

SIZES = {"Small": 120, "Medium": 170, "Large": 240}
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


def run(args):
    import tkinter as tk
    from . import windows

    if windows.already_running():
        return
    root = tk.Tk()
    root.overrideredirect(True)
    root.attributes("-topmost", True)
    size = tk.IntVar(value=SIZES["Medium"])
    autostart = tk.BooleanVar(value=startup_file().exists())
    state = {"frame": 0, "percent": None, "plugged": False, "message": "", "until": 0, "last": "", "demo": args.demo}

    def place(x=None, y=None):
        width, height = size.get(), round(size.get() * art.H / art.W)
        x = root.winfo_screenwidth() - width - 24 if x is None else x
        y = root.winfo_screenheight() - height - 70 if y is None else y
        root.geometry(f"{width}x{height}+{x}+{y}")

    place()
    root.update_idletasks()
    handle = windows.make_see_through(root)

    def tick():
        frame = state["frame"]
        if state["demo"]:
            percent, plugged = DEMO[(frame // 20) % len(DEMO)]
        elif args.level is not None:
            percent, plugged = args.level, args.plugged
        elif frame % 8 == 0:
            percent, plugged = windows.battery()
        else:
            percent, plugged = state["percent"], state["plugged"]
        state["percent"], state["plugged"] = percent, plugged
        due = reminder(percent, plugged)
        if due != state["last"]:  # say it once each time the condition starts
            state.update(last=due, message=due, until=frame + 60)
        message = state["message"] if frame < state["until"] else ""
        windows.show(handle, art.draw(percent, plugged, frame, message, size.get()))
        state["frame"] = frame + 1
        root.after(150, tick)

    def press(event):
        state["grab"] = (event.x_root - root.winfo_x(), event.y_root - root.winfo_y())

    def drag(event):
        dx, dy = state["grab"]
        root.geometry(f"+{event.x_root - dx}+{event.y_root - dy}")

    def toggle_autostart():
        if autostart.get():
            startup_file().write_text(launch_line(), encoding="utf-8")
        else:
            startup_file().unlink(missing_ok=True)

    menu = tk.Menu(root, tearoff=False)
    for name, width in SIZES.items():
        menu.add_radiobutton(label=name, variable=size, value=width, command=lambda: place(root.winfo_x(), root.winfo_y()))
    menu.add_separator()
    menu.add_checkbutton(label="Start with Windows", variable=autostart, command=toggle_autostart)
    menu.add_command(label="Show all moods", command=lambda: state.update(demo=not state["demo"]))
    menu.add_separator()
    menu.add_command(label="Quit", command=root.destroy)
    root.bind("<ButtonPress-1>", press)
    root.bind("<B1-Motion>", drag)
    root.bind("<Button-3>", lambda e: menu.tk_popup(e.x_root, e.y_root))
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
        print("Battery Buddy is on your desktop. Right-click it to resize or quit.")
        return
    run(args)


if __name__ == "__main__":
    main()
