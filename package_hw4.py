"""Build the E3 hand-in from the Starfruit source directory.

python -B package_hw4.py --draft
python -B package_hw4.py --group Group1

The final mode reads the first page with pypdf. The team must check the
discussion, credits and published video before setting confirmed to true.
"""
import argparse
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
from tempfile import NamedTemporaryFile
import unicodedata
from urllib.parse import parse_qs, urlsplit
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parent
SOURCE = (
    "starfruit.py", "garden.py", "wavefield.py", "foley.py", "finish.py",
    "check_movie.py", "verify_effects.py", "verify_motion.py", "verify_sync.py",
    "requirements.txt", "score.wav", "README.md",
)


def required(record, key):
    value = record.get(key) if isinstance(record, dict) else None
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"Missing text for {key}")
    if value.strip().lower() in {"todo", "tbd", "n/a", "待填", "待補", "待確認", "未填", "-", "?"}:
        raise ValueError(f"Replace the placeholder in {key}")
    return value.strip()


def youtube_url(value):
    """Only check URL structure. No network or upload is performed."""
    url = urlsplit(value)
    if url.scheme not in ("http", "https") or not url.hostname:
        return False
    host = url.hostname.lower()
    path = url.path.strip("/")
    if host in ("youtu.be", "www.youtu.be"):
        video = path
    elif host in ("youtube.com", "www.youtube.com", "m.youtube.com", "music.youtube.com"):
        if path == "watch":
            video = parse_qs(url.query).get("v", [""])[0]
        elif path.startswith(("shorts/", "embed/", "live/")):
            video = path.split("/", 1)[1]
        else:
            return False
    else:
        return False
    return bool(re.fullmatch(r"[A-Za-z0-9_-]{11}", video))


def verify_final(group, pdf):
    if not re.fullmatch(r"Group[1-9][0-9]*", group):
        raise ValueError("Use the official group ID, e.g. Group1")
    raw = (ROOT / "report_data.json").read_bytes()
    data = json.loads(raw.decode("utf-8-sig"))
    if required(data, "group") != group:
        raise ValueError("Group ID differs from report_data.json")
    members = data.get("members")
    if not isinstance(members, list) or not 1 <= len(members) <= 3:
        raise ValueError("Expected one to three members")
    for member in members:
        for key in ("name", "student_id", "role", "contribution"):
            required(member, key)
    required(data, "discussion")
    if not youtube_url(required(data, "youtube")):
        raise ValueError("Provide the final YouTube video URL")
    if data.get("confirmed") is not True:
        raise ValueError("Have the team confirm the data before final packaging")
    saved = (ROOT / "report.sha256").read_text(encoding="ascii").strip()
    if hashlib.sha256(raw + b"\0" + pdf).hexdigest() != saved:
        raise ValueError("Report or team data changed. Regenerate the final report")

    try:
        from pypdf import PdfReader
        from pypdf.errors import PdfReadError
    except ImportError as exc:
        raise ValueError("Install pypdf to check the final report cover") from exc
    try:
        document = PdfReader(BytesIO(pdf))
        if not 1 <= len(document.pages) <= 7:
            raise ValueError("Report may have at most six pages plus the cover")
        cover = unicodedata.normalize("NFKC", document.pages[0].extract_text() or "")
    except PdfReadError as exc:
        raise ValueError("Could not read report.pdf") from exc
    numbers = re.findall(r"(?<![A-Za-z0-9])Group\s*([0-9]+)(?![A-Za-z0-9])", cover, re.I)
    if set(numbers) != {group[5:]} or re.search(r"\bDRAFT\b|草稿", cover, re.I):
        raise ValueError("The final report cover must show the requested group ID and no draft mark")


def build(group):
    pdf = (ROOT / "report.pdf").read_bytes()
    if not pdf.startswith(b"%PDF-"):
        raise ValueError("Invalid report.pdf")
    if group is not None:
        verify_final(group, pdf)
    files = {"report.pdf": pdf}
    for name in SOURCE:
        data = (ROOT / name).read_bytes()
        if not data.strip():
            raise ValueError(f"Empty input file: {name}")
        files["src/" + name] = data

    # Whitelist only. The working data, hash, movies and QA images stay local.
    target = ROOT / (f"{group}_HW4.zip" if group is not None else "Starfruit-HW4-draft.zip")
    with NamedTemporaryFile(dir=ROOT, suffix=".tmp", delete=False) as tmp:
        staging = Path(tmp.name)
    try:
        with ZipFile(staging, "w") as archive:
            for name, data in files.items():
                archive.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
        with ZipFile(staging) as archive:
            if archive.namelist() != list(files) or any(
                    archive.read(name) != data for name, data in files.items()):
                raise ValueError("Archive verification failed")
        staging.replace(target)
    finally:
        staging.unlink(missing_ok=True)
    return target


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Package Starfruit for ICG HW4")
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--draft", action="store_true", help="Build a preview archive only")
    modes.add_argument("--group", help="Build the final archive for this Group ID")
    args = parser.parse_args()
    try:
        output = build(args.group)
    except (ValueError, OSError) as exc:
        parser.error(str(exc))
    print(output.name, "(report.pdf + 12 files in src/)")
