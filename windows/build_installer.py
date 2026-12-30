from __future__ import annotations

import argparse
import os
import shutil
import subprocess
import sys
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUTPUT = ROOT / "dist-windows"
RUNTIME = OUTPUT / "runtime"
SITE_PACKAGES = RUNTIME / "Lib" / "site-packages"
PYTHON_EMBED_URL = "https://www.python.org/ftp/python/3.12.8/python-3.12.8-embed-amd64.zip"


def run(command: list[str], cwd: Path = ROOT) -> None:
    print(" ".join(command), flush=True)
    if os.name == "nt" and command and Path(command[0]).suffix.lower() in {".cmd", ".bat"}:
        subprocess.run(subprocess.list2cmdline(command), cwd=cwd, check=True, shell=True)
    else:
        subprocess.run(command, cwd=cwd, check=True)


def find_iscc() -> str | None:
    configured = os.environ.get("INNO_SETUP_ISCC")
    if configured:
        return configured
    executable = shutil.which("iscc")
    if executable:
        return executable
    candidates = [
        Path(r"C:\Program Files (x86)\Inno Setup 6\ISCC.exe"),
        Path(r"C:\Program Files\Inno Setup 6\ISCC.exe"),
    ]
    return next((str(candidate) for candidate in candidates if candidate.exists()), None)


def extract_zip(archive_path: Path, destination: Path) -> None:
    destination.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(archive_path) as archive:
        archive.extractall(destination)


def write_runtime_requirements(destination: Path) -> Path:
    source = ROOT / "backend" / "requirements.txt"
    lines = [
        line
        for line in source.read_text(encoding="utf-8").splitlines()
        if line.strip() and not line.lstrip().startswith("pytest")
    ]
    if not any(line.startswith("setuptools") for line in lines):
        lines.append("setuptools")
    destination.write_text("\n".join(lines) + "\n", encoding="utf-8")
    return destination


def complete_python_runtime() -> None:
    python_home = Path(sys.base_prefix)
    for source in (python_home / "DLLs").glob("*.pyd"):
        shutil.copy2(source, RUNTIME / source.name)
    system_dir = Path(os.environ.get("SystemRoot", r"C:\Windows")) / "System32"
    for name in [
        "sqlite3.dll",
        "vcruntime140.dll",
        "vcruntime140_1.dll",
        "msvcp140.dll",
        "msvcp140_1.dll",
        "msvcp140_2.dll",
    ]:
        candidates = [python_home / name, python_home / "DLLs" / name, system_dir / name]
        source = next((candidate for candidate in candidates if candidate.exists()), None)
        if source:
            shutil.copy2(source, RUNTIME / name)


def prepare_runtime() -> None:
    if OUTPUT.exists():
        shutil.rmtree(OUTPUT)
    RUNTIME.mkdir(parents=True)
    frontend = ROOT / "frontend"
    npm = shutil.which("npm")
    if not npm or not shutil.which("node"):
        raise RuntimeError("Node.js et npm sont nécessaires sur la machine de construction.")
    run([npm, "ci"], frontend)
    run([npm, "run", "build"], frontend)

    embed_archive = OUTPUT / "python-embed.zip"
    print(f"Téléchargement de Python : {PYTHON_EMBED_URL}", flush=True)
    urllib.request.urlretrieve(PYTHON_EMBED_URL, embed_archive)
    extract_zip(embed_archive, RUNTIME)
    complete_python_runtime()
    SITE_PACKAGES.mkdir(parents=True, exist_ok=True)

    wheels = OUTPUT / "wheels"
    wheels.mkdir()
    requirements = write_runtime_requirements(OUTPUT / "requirements-runtime.txt")
    run(
        [
            sys.executable,
            "-m",
            "pip",
            "download",
            "--only-binary=:all:",
            "--platform",
            "win_amd64",
            "--python-version",
            "312",
            "--implementation",
            "cp",
            "--abi",
            "cp312",
            "--dest",
            str(wheels),
            "-r",
            str(requirements),
        ]
    )
    for wheel in wheels.glob("*.whl"):
        extract_zip(wheel, SITE_PACKAGES)

    shutil.copytree(
        ROOT / "backend" / "app",
        RUNTIME / "backend" / "app",
        ignore=shutil.ignore_patterns("__pycache__", "*.pyc", "*.pyo", ".env", "*.db", "*.sqlite", "*.sqlite3"),
    )
    shutil.copytree(frontend / "dist", RUNTIME / "frontend" / "dist")
    shutil.copy2(ROOT / "windows" / "launcher.py", RUNTIME / "launcher.py")
    shutil.copy2(ROOT / "windows" / "start-cio-fusion.bat", OUTPUT / "start-cio-fusion.bat")
    shutil.copy2(ROOT / "windows" / "README-WINDOWS.txt", OUTPUT / "README-WINDOWS.txt")
    shutil.copy2(ROOT / ".env.example", OUTPUT / ".env.example")
    shutil.copy2(ROOT / "windows" / "cio-fusion.iss", OUTPUT / "cio-fusion.iss")

    required_files = {
        "Python": RUNTIME / "python.exe",
        "backend": RUNTIME / "backend" / "app" / "main.py",
        "frontend": RUNTIME / "frontend" / "dist" / "index.html",
        "FastAPI": SITE_PACKAGES / "fastapi",
        "SQLite": RUNTIME / "_sqlite3.pyd",
        "SSL": RUNTIME / "_ssl.pyd",
    }
    missing = [name for name, path in required_files.items() if not path.exists()]
    if missing:
        raise RuntimeError("Fichiers runtime manquants : " + ", ".join(missing))

    embed_archive.unlink(missing_ok=True)
    requirements.unlink(missing_ok=True)
    shutil.rmtree(wheels)


def main() -> None:
    parser = argparse.ArgumentParser(description="Construit l’installateur Windows CIO Fusion.")
    parser.add_argument("--prepare-only", action="store_true", help="Prépare le runtime sans compiler le setup.exe.")
    args = parser.parse_args()
    if os.name != "nt" or sys.maxsize <= 2**32:
        raise SystemExit("Exécutez ce script avec Python 3.12 64 bits sous Windows.")
    if sys.version_info[:2] != (3, 12):
        raise SystemExit("Utilisez Python 3.12 64 bits sur la machine de construction.")

    iscc = None if args.prepare_only else find_iscc()
    if not args.prepare_only and not iscc:
        raise SystemExit("Inno Setup 6 est requis. Définissez INNO_SETUP_ISCC ou installez Inno Setup.")
    prepare_runtime()
    if args.prepare_only:
        print(f"Runtime préparé : {RUNTIME}")
        return
    run([iscc, str(OUTPUT / "cio-fusion.iss")], OUTPUT)
    print(f"Installateur créé : {OUTPUT / 'CIO-FUSION-Setup-Windows.exe'}")


if __name__ == "__main__":
    main()
