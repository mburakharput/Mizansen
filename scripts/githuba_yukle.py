"""Push the audited local Mizansen snapshot to the existing feature PR branch."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path

REPO = "https://github.com/mburakharput/Mizansen.git"
BRANCH = "feature/guided-home-workflow"
ROOT = Path(__file__).resolve().parents[1]


def run(*args, cwd=None, check=True):
    print("$", " ".join(map(str, args)), flush=True)
    return subprocess.run(args, cwd=cwd, check=check)


def main():
    if not (ROOT / "mizansen" / "window.py").is_file():
        raise RuntimeError("Mizansen kaynak dosyalari bulunamadi.")
    # Model metadata is safe to publish; actual ONNX weights remain outside git.
    required_metadata = (
        "models/clip-fast/manifest.json",
        "models/faces/manifest.json",
    )
    for rel in required_metadata:
        if not (ROOT / rel).is_file():
            raise RuntimeError("GitHub paketinde gerekli model tanim dosyasi eksik: " + rel)
    print("1/4: Tum yerel testler calistiriliyor...", flush=True)
    run(sys.executable, "-m", "unittest", "discover", "-s", "tests", "-q", cwd=ROOT)
    print("2/4: GitHub gelistirme dali cekiliyor...", flush=True)
    with tempfile.TemporaryDirectory(prefix="mizansen-github-") as temp:
        checkout = Path(temp) / "repo"
        run("git", "clone", "--branch", BRANCH, "--single-branch", REPO, str(checkout))
        # Only reviewed source files; never upload model weights, test artifacts or secrets.
        manifest = (ROOT / "scripts" / "github_dosya_listesi.txt").read_text(encoding="utf-8").splitlines()
        for rel in manifest:
            if not rel.strip():
                continue
            source = ROOT / rel
            target = checkout / rel
            if not source.is_file():
                raise RuntimeError("Eksik kaynak: " + rel)
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(source.read_bytes())
        run("git", "add", "--", *manifest, cwd=checkout)
        diff = subprocess.run(["git", "diff", "--cached", "--quiet"], cwd=checkout)
        if diff.returncode == 0:
            print("Yerel kod GitHub gelistirme daliyla ayni. Degisiklik yok.")
            return
        if diff.returncode != 1:
            raise RuntimeError("Git degisiklik kontrolu basarisiz.")
        print("3/4: Degisiklikler kaydediliyor...", flush=True)
        # Set identity for this commit only; do not change system/global Git settings.
        run("git", "-c", "user.name=mburakharput",
            "-c", "user.email=336268245+mburakharput@users.noreply.github.com",
            "commit", "-m", "Mizansen: guided photo workflow, model validation and UI improvements", cwd=checkout)
        print("4/4: Yalnizca gelistirme dalina gonderiliyor...", flush=True)
        run("git", "push", "origin", "HEAD:" + BRANCH, cwd=checkout)
    print("BASARILI: PR #5 guncellendi. main dalina dokunulmadi.")
    print("https://github.com/mburakharput/Mizansen/pull/5")


if __name__ == "__main__":
    try:
        main()
    except (OSError, subprocess.CalledProcessError, RuntimeError) as exc:
        print("AKTARIM BASARISIZ:", exc, file=sys.stderr)
        sys.exit(1)
