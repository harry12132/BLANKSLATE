from __future__ import annotations

import argparse
import os
import plistlib
import shutil
import subprocess
import sys
from pathlib import Path


LABEL = "com.blankslate.observer"


def main() -> int:
    parser = argparse.ArgumentParser(description="Install or remove the BLANKSLATE macOS background service.")
    parser.add_argument("--uninstall", action="store_true", help="Remove the login service.")
    args = parser.parse_args()

    if sys.platform != "darwin":
        print("The LaunchAgent installer only works on macOS.")
        return 1

    domain = f"gui/{os.getuid()}"
    launch_agents = Path.home() / "Library" / "LaunchAgents"
    plist_path = launch_agents / f"{LABEL}.plist"

    if args.uninstall:
        subprocess.run(["launchctl", "bootout", domain, str(plist_path)], check=False)
        plist_path.unlink(missing_ok=True)
        print("BLANKSLATE login service removed.")
        return 0

    project = Path(__file__).resolve().parents[1]
    data_dir = project / "data"
    (data_dir / "logs").mkdir(parents=True, exist_ok=True)

    python = sys.executable
    caffeinate = shutil.which("caffeinate")
    program = [python, "-m", "blankslate"]
    if caffeinate:
        program = [caffeinate, "-i", *program]

    config = {
        "Label": LABEL,
        "ProgramArguments": program,
        "WorkingDirectory": str(project),
        "RunAtLoad": True,
        "KeepAlive": True,
        "ProcessType": "Background",
        "EnvironmentVariables": {"PYTHONUNBUFFERED": "1"},
        "StandardOutPath": str(data_dir / "logs" / "observer.log"),
        "StandardErrorPath": str(data_dir / "logs" / "observer-error.log"),
    }

    launch_agents.mkdir(parents=True, exist_ok=True)
    plist_path.write_bytes(plistlib.dumps(config))
    subprocess.run(["launchctl", "bootout", domain, str(plist_path)], check=False)
    result = subprocess.run(["launchctl", "bootstrap", domain, str(plist_path)], check=False)
    if result.returncode:
        print(f"Could not load LaunchAgent. Inspect {plist_path}")
        return result.returncode

    print("BLANKSLATE is installed and will start at login.")
    print("It will restart if the process exits. The Mac must remain awake to compute.")
    print("Observer: http://127.0.0.1:8765")
    print(f"Logs: {data_dir / 'logs'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
