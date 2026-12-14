"""Stage an existing onedir build with source, notices and checksums; no upload."""
import argparse
import hashlib
from pathlib import Path
import shutil
import sys
import zipfile

ROOT = Path(__file__).resolve().parents[1]
IGNORE = {".git", ".venv", "__pycache__", "build", "dist"}
ALLOWED = {".py", ".md", ".ps1", ".yaml", ".yml", ".txt", ".ico", ".spec", ".svg", ".png", ".gif", ".mp4"}
VERSION = "v0.2.0"


def archive_tree(root, path, prefix):
    with zipfile.ZipFile(path, "w", zipfile.ZIP_DEFLATED) as z:
        for item in sorted(root.rglob("*")):
            relative = item.relative_to(root)
            if item.is_file() and not any(v in IGNORE for v in relative.parts):
                if item.suffix in ALLOWED or item.name in {"LICENSE", ".gitignore"}:
                    z.write(item, Path(prefix)/relative)
    with zipfile.ZipFile(path) as z:
        assert z.testzip() is None


def prepare(build, destination):
    destination.mkdir(parents=True, exist_ok=True)
    stage = destination / ("CodexMeter-" + VERSION + "-windows-x64")
    if stage.exists():
        raise FileExistsError("Use an empty output directory; release staging will not overwrite.")
    shutil.copytree(build, stage)
    for name in ("LICENSE", "SOURCE_LICENSE.md", "THIRD_PARTY_NOTICES.md", "PRIVACY.md",
                 "SERVICES.md", "RELEASE_NOTES.md"):
        shutil.copy2(ROOT/name, stage/name)
    shutil.copytree(ROOT/"licenses", stage/"licenses")
    packages = Path(sys.prefix)/"Lib"/"site-packages"
    for distname in ("pyside6_essentials", "pyside6_addons", "shiboken6", "pyinstaller", "altgraph", "packaging"):
        matches = list(packages.glob(distname+"-*.dist-info"))
        if len(matches) != 1:
            raise RuntimeError("Could not identify dependency version: " + distname)
        metadata = matches[0]
        license_dir = stage/"licenses"/metadata.name
        license_dir.mkdir(parents=True)
        shutil.copy2(metadata/"METADATA", license_dir/"METADATA.txt")
        for item in metadata.iterdir():
            if "license" in item.name.lower() or item.name == "COPYING":
                if item.is_dir():
                    shutil.copytree(item, license_dir/item.name)
                else:
                    shutil.copy2(item, license_dir/item.name)
    python_license = Path(sys.base_prefix)/"LICENSE.txt"
    shutil.copy2(python_license, stage/"licenses"/"Python-LICENSE.txt")
    shutil.copy2(ROOT/"assets/app/LICENSE", stage/"licenses"/"Lucide-LICENSE.txt")
    shutil.copytree(ROOT/"assets/app", stage/"application-source",
                    ignore=shutil.ignore_patterns(".venv", "build", "dist", "__pycache__", "*.pyc"))
    # The application MIT license does not replace the Lucide notice above.
    shutil.copy2(ROOT/"LICENSE", stage/"application-source"/"APPLICATION-LICENSE.txt")
    binary_zip = destination/(stage.name+".zip")
    with zipfile.ZipFile(binary_zip, "w", zipfile.ZIP_DEFLATED) as z:
        for item in sorted(stage.rglob("*")):
            if item.is_file():
                z.write(item, Path(stage.name)/item.relative_to(stage))
    source_zip = destination/("codex-usage-meter-"+VERSION+"-source.zip")
    archive_tree(ROOT, source_zip, "codex-usage-meter")
    manifest = []
    for path in (binary_zip, source_zip):
        digest = hashlib.sha256(path.read_bytes()).hexdigest()
        manifest.append(f"{digest}  {path.name}")
        print(path)
    for name in ("demo.gif", "demo.mp4"):
        item = ROOT/"docs"/name
        if item.is_file():
            target = destination/name
            shutil.copy2(item, target)
            manifest.append(hashlib.sha256(target.read_bytes()).hexdigest()+"  "+target.name)
    (destination/"SHA256SUMS.txt").write_text("\n".join(manifest)+"\n", encoding="utf-8")
    print(destination/"SHA256SUMS.txt")


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--build", type=Path, default=ROOT/"assets/app/dist/CodexMeter")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    prepare(args.build, args.output)
