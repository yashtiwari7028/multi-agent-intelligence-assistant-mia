#!/usr/bin/env python3
"""
Multi-Agent AI Research Assistant — Unified Startup CLI
========================================================
Usage:
  python start.py              # Start everything (Ollama + backend + frontend)
  python start.py --backend    # Backend only
  python start.py --frontend   # Frontend only
  python start.py --stop       # Kill all services on ports 8000 & 5173
"""

import os
import sys
import time
import json
import signal
import socket
import argparse
import subprocess
import urllib.request
from pathlib import Path

# ── Paths ────────────────────────────────────────────────────────────────────
ROOT         = Path(__file__).parent.resolve()
VENV_PYTHON  = ROOT / "venv" / "bin" / "python3"
VENV_PIP     = ROOT / "venv" / "bin" / "pip"
FRONTEND_DIR = ROOT / "frontend"
LOGS_DIR     = ROOT / "logs"
OLLAMA_MODEL = "deepseek-r1:3b"

OLLAMA_CANDIDATES = [
    "/opt/homebrew/opt/ollama/bin/ollama",
    "/opt/homebrew/bin/ollama",
    "/usr/local/bin/ollama",
]

# ── ANSI colours ─────────────────────────────────────────────────────────────
G = "\033[92m"; R = "\033[91m"; Y = "\033[93m"; B = "\033[94m"; BOLD = "\033[1m"; RST = "\033[0m"

def ok(msg):    print(f"{G}  ✓ {msg}{RST}")
def err(msg):   print(f"{R}  ✗ {msg}{RST}")
def info(msg):  print(f"{Y}  → {msg}{RST}")
def hdr(msg):   print(f"{B}{BOLD}{msg}{RST}")

# ── Process registry ─────────────────────────────────────────────────────────
_procs: list[subprocess.Popen] = []

def _cleanup(sig=None, frame=None):
    print(f"\n{Y}Shutting down all services...{RST}")
    for p in _procs:
        try:
            p.terminate()
        except Exception:
            pass
    _kill_port(8000)
    _kill_port(5173)
    print(f"{G}All services stopped.{RST}")
    sys.exit(0)

signal.signal(signal.SIGINT,  _cleanup)
signal.signal(signal.SIGTERM, _cleanup)

# ── Helpers ───────────────────────────────────────────────────────────────────
def _kill_port(port: int):
    r = subprocess.run(["lsof", "-ti", f":{port}"], capture_output=True, text=True)
    for pid in r.stdout.strip().split("\n"):
        if pid:
            subprocess.run(["kill", "-9", pid], capture_output=True)

def _wait_port(port: int, timeout: int = 30, label: str = "") -> bool:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            with socket.create_connection(("127.0.0.1", port), timeout=1):
                return True
        except OSError:
            time.sleep(1)
    err(f"{label} did not become ready within {timeout}s — check logs/")
    return False

def _find_ollama() -> str | None:
    for path in OLLAMA_CANDIDATES:
        if Path(path).exists():
            return path
    r = subprocess.run(["which", "ollama"], capture_output=True, text=True)
    return r.stdout.strip() or None

def _ollama_running() -> bool:
    try:
        urllib.request.urlopen("http://localhost:11434/api/tags", timeout=2)
        return True
    except Exception:
        return False

def _model_pulled() -> bool:
    try:
        resp = urllib.request.urlopen("http://localhost:11434/api/tags", timeout=5)
        data = json.loads(resp.read())
        names = [m["name"] for m in data.get("models", [])]
        base = OLLAMA_MODEL.split(":")[0]
        return any(base in n for n in names)
    except Exception:
        return False

# ── Setup steps ───────────────────────────────────────────────────────────────
def step_ollama() -> bool:
    hdr("[1/4] Ollama (local LLM)")
    ollama = _find_ollama()
    if not ollama:
        err("Ollama not installed. Run:  brew install ollama")
        return False

    if not _ollama_running():
        info("Starting Ollama server...")
        env = {**os.environ, "OLLAMA_FLASH_ATTENTION": "1", "OLLAMA_KV_CACHE_TYPE": "q8_0"}
        p = subprocess.Popen(
            [ollama, "serve"],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        _procs.append(p)
        if not _wait_port(11434, 15, "Ollama"):
            return False

    if not _model_pulled():
        info(f"Pulling {OLLAMA_MODEL} (~4.7 GB, first run only — please wait)...")
        r = subprocess.run([ollama, "pull", OLLAMA_MODEL])
        if r.returncode != 0:
            err(f"Failed to pull {OLLAMA_MODEL}")
            return False

    ok(f"Ollama ready | model: {OLLAMA_MODEL}")
    return True


def step_python() -> bool:
    hdr("[2/4] Python environment")
    if not VENV_PYTHON.exists():
        info("Creating virtual environment...")
        subprocess.run([sys.executable, "-m", "venv", str(ROOT / "venv")], check=True)

    r = subprocess.run([str(VENV_PYTHON), "-c", "import langchain_ollama"], capture_output=True)
    if r.returncode != 0:
        info("Installing Python dependencies...")
        subprocess.run(
            [str(VENV_PIP), "install", "-r", str(ROOT / "requirements.txt"), "-q"],
            check=True,
        )
    ok("Python environment ready")
    return True


def step_frontend_deps() -> bool:
    hdr("[3/4] Frontend dependencies")
    r = subprocess.run(["which", "npm"], capture_output=True, text=True)
    if r.returncode != 0:
        err("npm not found. Install Node.js ≥ 18 from https://nodejs.org")
        return False

    if not (FRONTEND_DIR / "node_modules").exists():
        info("Running npm install...")
        subprocess.run(["npm", "install", "--silent"], cwd=str(FRONTEND_DIR), check=True)

    ok("Frontend dependencies ready")
    return True


def step_start_services(backend: bool = True, frontend: bool = True) -> bool:
    hdr("[4/4] Starting services")
    LOGS_DIR.mkdir(exist_ok=True)

    if backend:
        _kill_port(8000)
        info("Starting FastAPI backend on :8000...")
        env = {**os.environ, "OLLAMA_BASE_URL": "http://localhost:11434"}
        bp = subprocess.Popen(
            [str(VENV_PYTHON), "main.py"],
            cwd=str(ROOT),
            env=env,
            stdout=open(LOGS_DIR / "backend.log", "w"),
            stderr=subprocess.STDOUT,
        )
        _procs.append(bp)
        if not _wait_port(8000, 25, "Backend"):
            return False
        ok("Backend  → http://localhost:8000")
        ok("API docs → http://localhost:8000/docs")

    if frontend:
        r = subprocess.run(["which", "npm"], capture_output=True, text=True)
        if r.returncode != 0:
            err("npm not found — skipping frontend")
        else:
            _kill_port(5173)
            info("Starting Vite frontend on :5173...")
            fp = subprocess.Popen(
                ["npm", "run", "dev", "--", "--host"],
                cwd=str(FRONTEND_DIR),
                stdout=open(LOGS_DIR / "frontend.log", "w"),
                stderr=subprocess.STDOUT,
            )
            _procs.append(fp)
            if not _wait_port(5173, 30, "Frontend"):
                return False
            ok("Frontend → http://localhost:5173")

    return True


# ── Banner ────────────────────────────────────────────────────────────────────
def _banner():
    print(f"""
{BOLD}╔══════════════════════════════════════════════════════╗
║   Multi-Agent AI Research Assistant                  ║
║   One-command startup                                ║
╚══════════════════════════════════════════════════════╝{RST}
""")

def _ready_banner():
    print(f"""
{G}{BOLD}╔══════════════════════════════════════════════════════╗
║  ✓  Everything is running!                           ║
╠══════════════════════════════════════════════════════╣
║   Open in browser:  http://localhost:5173            ║
║   Backend API:      http://localhost:8000            ║
║   API Docs:         http://localhost:8000/docs       ║
║   Health check:     http://localhost:8000/health     ║
╠══════════════════════════════════════════════════════╣
║   Logs:  logs/backend.log  |  logs/frontend.log      ║
║   Press Ctrl+C to stop all services                  ║
╚══════════════════════════════════════════════════════╝{RST}
""")


# ── Main ──────────────────────────────────────────────────────────────────────
def main():
    p = argparse.ArgumentParser(
        description="Multi-Agent AI Research Assistant — Unified Startup CLI",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__,
    )
    p.add_argument("--backend",       action="store_true", help="Start backend only")
    p.add_argument("--frontend",      action="store_true", help="Start frontend only")
    p.add_argument("--stop",          action="store_true", help="Kill services on :8000 & :5173")
    p.add_argument("--no-ollama",     action="store_true", help="Skip Ollama check (if already running)")
    args = p.parse_args()

    # ── Stop mode ────────────────────────────────────────────────────────────
    if args.stop:
        info("Killing services on ports 8000 and 5173...")
        _kill_port(8000)
        _kill_port(5173)
        ok("Done.")
        return

    _banner()

    want_backend  = not args.frontend   # default: both
    want_frontend = not args.backend

    # ── Ollama ───────────────────────────────────────────────────────────────
    if want_backend and not args.no_ollama:
        if not step_ollama():
            sys.exit(1)

    # ── Python venv ──────────────────────────────────────────────────────────
    if want_backend:
        if not step_python():
            sys.exit(1)

    # ── Frontend deps ────────────────────────────────────────────────────────
    if want_frontend:
        if not step_frontend_deps():
            err("Frontend setup failed. Backend will still run.")
            want_frontend = False

    # ── Start services ───────────────────────────────────────────────────────
    if not step_start_services(backend=want_backend, frontend=want_frontend):
        err("Startup failed — check logs/ for details.")
        _cleanup()

    _ready_banner()

    # Keep alive; watch for crashed children
    try:
        while True:
            for proc in _procs:
                if proc.poll() is not None:
                    print(f"{Y}  ⚠  A service exited (PID {proc.pid}). Check logs/.{RST}")
            time.sleep(5)
    except KeyboardInterrupt:
        _cleanup()


if __name__ == "__main__":
    main()
