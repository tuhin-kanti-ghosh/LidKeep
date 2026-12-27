<div align="center">
  <img src="assets/laptop.png" width="820" alt="A sleek laptop glowing in the dark">
  <h1>LidKeep</h1>
  <p><strong>Keep your laptop awake while a local job runs.</strong></p>
  <p>
    <a href="https://github.com/tuhin-kanti-ghosh/LidKeep/actions/workflows/test.yml"><img src="https://github.com/tuhin-kanti-ghosh/LidKeep/actions/workflows/test.yml/badge.svg?branch=main" alt="Tests"></a>
    <img src="https://img.shields.io/badge/platform-Linux%20%7C%20macOS%20%7C%20Windows-2f81f7" alt="Linux, macOS, Windows">
    <img src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white" alt="Python 3.10+">
    <img src="https://img.shields.io/badge/dependencies-none-49efbb" alt="No dependencies">
    <a href="LICENSE"><img src="https://img.shields.io/github/license/tuhin-kanti-ghosh/LidKeep" alt="MIT License"></a>
  </p>
</div>

Long-running local work — training runs, renders, builds, downloads — pauses when the laptop decides to sleep. LidKeep holds the operating system's own sleep request while your job runs and releases it as soon as the job exits or you press **Stop**.

| Platform | Mechanism | What it protects against |
| --- | --- | --- |
| Linux | `systemd-inhibit` | Sleep and lid-switch events |
| Windows | `SetThreadExecutionState` | Idle sleep — set the plugged-in lid action to **Do nothing** |
| macOS | `caffeinate -i` | Idle sleep — closed-display use needs the setup below |

It is a single Python file, uses no pip packages for terminal use, and ships two modes: a small desktop window with a **Keep awake** toggle, or a headless wrapper around any command.

## Start in under a minute

Open a terminal in this folder. If your AI harness is already running, leave it alone and launch LidKeep alongside it.

| Mode | Linux and macOS | Windows PowerShell |
| --- | --- | --- |
| Desktop | `python3 lidkeep.py --gui` | `py -3 lidkeep.py --gui` |
| Until Ctrl+C | `python3 lidkeep.py` | `py -3 lidkeep.py` |
| One job | `python3 lidkeep.py -- python3 train.py` | `py -3 lidkeep.py -- py -3 train.py` |

In the desktop window, select **Keep awake** and wait for **Active**. Select **Stop** or close the window to release the request. Keep the launching terminal open. In one-job mode, replace the example command with your actual executable and arguments. The request ends when that foreground process exits, even if it leaves detached workers behind.

> [!IMPORTANT]
> **Before closing the lid.** Active means the sleep request started. Lid behavior depends on the operating system and hardware. Follow the platform steps below and run the short test before leaving a long job unattended.

## Platform setup

### Linux · systemd

Run from a local session with access to systemd-logind. LidKeep uses [systemd-inhibit](https://www.freedesktop.org/software/systemd/man/latest/systemd-inhibit.html) to request both sleep and lid-switch blocks. No system configuration files change. A desktop power manager may handle the lid independently. Check its settings if the laptop still sleeps.

On Linux the desktop window uses Tk when available and falls back to GTK 4 with Python GObject bindings. To copy this project into a new folder at `~/Projects/LidKeep`, run the following once from the downloaded directory.

```sh
sh install.sh
cd ~/Projects/LidKeep
python3 lidkeep.py --gui
```

For a terminal-independent session on Linux, use your systemd user manager. These commands start, inspect and stop the same session.

```sh
systemd-run --user --unit=lidkeep --collect "$(command -v python3)" "$PWD/lidkeep.py"
systemd-inhibit --list | grep LidKeep
systemctl --user stop lidkeep
```

### Windows · plugged-in operation

LidKeep uses [SetThreadExecutionState](https://learn.microsoft.com/en-us/windows/win32/api/winbase/nf-winbase-setthreadexecutionstate) to prevent idle sleep. Open **Control Panel → Power Options → Choose what closing the lid does**. Record the original setting, select **Do nothing** under **Plugged in**, and save. Leave the battery action unchanged. **Restore the original setting yourself after use.** Managed devices may restrict this option.

### macOS · closed-display operation

LidKeep uses the built-in `caffeinate -i` command for idle sleep. For closed-display use, connect power, an external display, a keyboard and a mouse or trackpad. Check [Apple accessory guidance](https://support.apple.com/en-us/102282). Keep the lid open if your Mac cannot operate in this configuration.

Windows and macOS desktop mode requires Python with Tk support. Run `python3 -m tkinter` or `py -3 -m tkinter` to check.

## Verify on your laptop

1. Plug in, place the laptop on a ventilated desk and start protection.
2. In a second terminal run the command below. On Windows replace `python3` with `py -3`.
3. Lock the screen, close the lid for 30 seconds, then reopen it. Check for missing seconds in the timestamps. A long gap means the job paused.
4. Stop LidKeep. On Linux, verify its entry has disappeared from `systemd-inhibit --list`.

```sh
python3 -u -c "import time; [print(time.ctime()) or time.sleep(1) for _ in range(90)]"
```

## Good to know

- Never put an awake laptop in a bag.
- Sleep protection consumes battery and can delay normal suspend.
- LidKeep cannot keep jobs alive through shutdown, logout, power loss, thermal protection or an application crash.
- Network connectivity can still change when the lid closes.

## Branding

<img src="assets/icon.png" width="56" alt="LidKeep icon">

Replace [assets/icon.png](assets/icon.png) with your own **64 × 64 transparent PNG** and restart the app. The window and README share this file. [assets/icon.svg](assets/icon.svg) is the editable original. Native dock and taskbar icons can depend on the Python launcher.

## Troubleshooting and tests

| Symptom | What to check |
| --- | --- |
| System bus denied | Run in your normal desktop terminal outside a restricted container. Verify access with `systemd-inhibit --list`. |
| No desktop display or missing toolkit | Omit `--gui` to use terminal mode. |
| Harness stops but timestamps continue | Check the harness logs, terminal lifetime and network connection. |
| Machine turns off completely | Investigate power and shutdown logs before relying on LidKeep. |

Run `python3 -m unittest discover -s tests -v` from this directory. The included GitHub Actions workflow runs tests across three operating systems. Tests simulate power requests. Physical lid behavior requires the device check above.

## License

[MIT](LICENSE) © 2026 Tuhin Kanti Ghosh
