"""Temporary sleep protection for local jobs."""
import argparse
import ctypes
import os
from pathlib import Path
import platform
import subprocess
import sys

ROOT = Path(__file__).resolve().parent
NOTES = {
    'Linux': 'Requests lid and sleep protection through systemd. Check desktop power settings.',
    'Windows': 'Idle sleep only. Set the plugged-in lid action to Do nothing first.',
    'Darwin': 'Idle sleep only. Closed-lid use requires a supported external display setup.',
}


def command_for(system, command):
    if system == 'Linux':
        return ['systemd-inhibit', '--what=handle-lid-switch:sleep', '--mode=block',
                '--who=LidKeep', '--why=Background work in progress', '--', *command]
    if system == 'Darwin':
        return ['/usr/bin/caffeinate', '-i', *command]
    if system == 'Windows':
        return command
    raise OSError('Unsupported platform: ' + system)


def run(command):
    system = platform.system()
    args = command_for(system, command)
    if system != 'Windows':
        os.execvp(args[0], args)
    state = ctypes.WinDLL('kernel32', use_last_error=True).SetThreadExecutionState
    state.argtypes = [ctypes.c_uint32]
    state.restype = ctypes.c_uint32
    if not state(0x80000001):  # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
        raise ctypes.WinError(ctypes.get_last_error())
    try:
        return subprocess.call(args)
    finally:
        if not state(0x80000000):
            print('Could not clear power request. Exiting.', file=sys.stderr)


def desktop():
    import queue
    import threading

    note = NOTES[platform.system()] + ' Lock your screen before closing the lid.'
    try:
        import tkinter as tk
        from tkinter import ttk
    except ImportError:
        if platform.system() != 'Linux':
            raise
        import gi
        gi.require_version('Gtk', '4.0')
        from gi.repository import Gtk, GLib, Gdk
        if Gdk.Display.get_default() is None:
            raise OSError('No desktop display. Run without --gui in a terminal.')
        loop = GLib.MainLoop()
        window = Gtk.Window(title='LidKeep', resizable=False)
        panel = Gtk.Box(orientation=Gtk.Orientation.VERTICAL, spacing=16,
                        margin_top=24, margin_bottom=24, margin_start=28, margin_end=28)
        window.set_child(panel)
        icon = Gtk.Image.new_from_file(str(ROOT / 'assets/icon.png'))
        icon.set_pixel_size(64)
        panel.append(icon)
        panel.append(Gtk.Label(label='LidKeep', css_classes=['title-1']))
        panel.append(Gtk.Label(label=note, wrap=True, max_width_chars=42, xalign=0))
        status = Gtk.Label(label='Off', wrap=True, max_width_chars=42)
        panel.append(status)
        button = Gtk.Button(label='Keep awake', css_classes=['suggested-action'])
        panel.append(button)
        panel.append(Gtk.Label(label='Closing this window ends protection.'))
        set_status, get_status = status.set_text, status.get_text

        def update_button(label, enabled=True):
            button.set_label(label)
            button.set_sensitive(enabled)

        def show():
            button.connect('clicked', lambda *_: toggle())
            window.connect('close-request', lambda *_: close_gtk())
            GLib.timeout_add(150, poll)
            window.present()
            loop.run()

        def close_gtk():
            stop()
            loop.quit()
            return False
    else:
        window = tk.Tk()
        window.title('LidKeep')
        window.resizable(False, False)
        panel = ttk.Frame(window, padding=28)
        panel.grid()
        icon = tk.PhotoImage(file=str(ROOT / 'assets/icon.png'))
        window.iconphoto(True, icon)
        ttk.Label(panel, image=icon).pack()
        ttk.Label(panel, text='LidKeep', font=('TkDefaultFont', 21, 'bold')).pack(pady=8)
        ttk.Label(panel, text=note,
                  wraplength=340, justify='center').pack()
        status = tk.StringVar(value='Off')
        ttk.Label(panel, textvariable=status, wraplength=350, justify='center').pack(pady=20)
        set_status, get_status = status.set, status.get
        button = ttk.Button(panel, text='Keep awake', command=lambda: toggle(), width=24)
        button.pack()
        ttk.Label(panel, text='Closing this window ends protection.').pack(pady=(16, 0))

        def update_button(label, enabled=True):
            button.configure(text=label, state='normal' if enabled else 'disabled')

        def show():
            def tick():
                poll()
                window.after(150, tick)
            window.protocol('WM_DELETE_WINDOW', lambda: (stop(), window.destroy()))
            tick()
            window.mainloop()

    def toggle():
        stop() if process else start()

    events = queue.Queue()
    process = None

    def monitor(child):
        for line in child.stdout:
            events.put((child, line.strip()))
        events.put((child, None))

    def stop():
        if process:
            process.stdin.close()
            update_button('Stopping…', False)
            set_status('Stopping…')

    def start():
        nonlocal process
        try:
            process = subprocess.Popen([sys.executable, str(Path(__file__).resolve()), '_session'],
                                       stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                                       stderr=subprocess.STDOUT, text=True, errors='replace')
        except OSError as error:
            set_status(str(error))
            return
        set_status('Requesting protection…')
        update_button('Stop')
        threading.Thread(target=monitor, args=(process,), daemon=True).start()

    def poll():
        nonlocal process
        while not events.empty():
            child, line = events.get()
            if child is not process:
                continue
            if line is None:
                code = child.wait()
                child.stdin.close()
                child.stdout.close()
                process = None
                if code == 0:
                    set_status('Off')
                elif get_status() in ('Active', 'Requesting protection…', 'Stopping…'):
                    set_status('Protection stopped unexpectedly. Check power permissions.')
                update_button('Keep awake')
            elif line:
                set_status('Active' if line == 'READY' else 'Notice • ' + line)
        return True

    show()


def main():
    if sys.argv[1:] == ['_session']:
        return run([sys.executable, '-c', "import sys; print('READY', flush=True); sys.stdin.read()"])
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--gui', action='store_true', help='Open the desktop controller')
    parser.add_argument('command', nargs=argparse.REMAINDER, help='-- PROGRAM [ARG ...]')
    options = parser.parse_args()
    if options.gui and options.command:
        parser.error('Use --gui on its own')
    if platform.system() not in NOTES:
        parser.error('Unsupported operating system')
    if options.gui:
        desktop()
        return 0
    print(NOTES[platform.system()], file=sys.stderr, flush=True)
    args = options.command
    if args[:1] == ['--']:
        args = args[1:]
        if not args:
            parser.error('Expected a program after --')
    if not args:
        args = [sys.executable, '-c', "import time; print('Active - Ctrl+C to stop', flush=True)\nwhile True: time.sleep(60)"]
    return run(args)


if __name__ == '__main__':
    try:
        sys.exit(main())
    except KeyboardInterrupt:
        sys.exit(130)
    except (OSError, ImportError) as exc:
        sys.exit(f'LidKeep: {exc}')
