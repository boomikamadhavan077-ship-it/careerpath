"""Start a Cloudflare Quick Tunnel for FastAPI (port 8000) and auto-update frontend/.env."""

from pathlib import Path
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[2]
FRONTEND_ENV = ROOT / "frontend" / ".env"
URL_RE = re.compile(r"https://[a-zA-Z0-9-]+\.trycloudflare\.com")


def update_frontend_env(public_url: str) -> None:
    if FRONTEND_ENV.exists():
        lines = FRONTEND_ENV.read_text(encoding="utf-8").splitlines()
    else:
        lines = []

    updated = False
    new_lines = []
    for line in lines:
        if line.startswith("EXPO_PUBLIC_API_URL="):
            new_lines.append(f"EXPO_PUBLIC_API_URL={public_url}")
            updated = True
        else:
            new_lines.append(line)
    if not updated:
        new_lines.append(f"EXPO_PUBLIC_API_URL={public_url}")

    FRONTEND_ENV.write_text("\n".join(new_lines) + "\n", encoding="utf-8")


def main() -> int:
    print("Starting Cloudflare Quick Tunnel for http://localhost:8000 ...")
    cmd = "npx --yes cloudflared tunnel --url http://localhost:8000"
    proc = subprocess.Popen(
        cmd,
        shell=True,
        stdout=subprocess.PIPE,
        stderr=subprocess.STDOUT,
        text=True,
        bufsize=1,
    )

    synced = False
    assert proc.stdout is not None
    try:
        for line in proc.stdout:
            sys.stdout.write(line)
            sys.stdout.flush()
            if not synced:
                match = URL_RE.search(line)
                if match:
                    tunnel_url = match.group(0)
                    update_frontend_env(tunnel_url)
                    synced = True
                    print("\n============================================================")
                    print(f"[OK] Automatically updated frontend/.env with: {tunnel_url}")
                    print("[OK] Leave this terminal open! Now open a 3rd terminal and run:")
                    print("     cd frontend")
                    print("     npx expo start --tunnel")
                    print("============================================================\n")
        return proc.wait()
    except KeyboardInterrupt:
        proc.terminate()
        return 0


if __name__ == "__main__":
    raise SystemExit(main())
