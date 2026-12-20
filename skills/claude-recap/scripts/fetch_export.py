#!/usr/bin/env python3
"""Receive a claude.ai data export through the user's own browser.

  fetch_export.py [--manifest FILE] [--downloads DIR] [--categories a,b,c] [--timeout SEC]

The export links only work for the logged-in account, so this opens each one in the
default browser and waits for the zip to land in the downloads folder. A file that is
already there is reused, because a link may stop working once it has been used. Links
are never printed.

Standard library only. Python 3.9+.
"""
import argparse
import datetime as dt
import json
import sys
import time
import webbrowser
import zipfile
from pathlib import Path
from urllib.parse import urlparse

sys.path.insert(0, str(Path(__file__).resolve().parent))

from load_export import parse_time  # noqa: E402

EXPORT_HOST = "claude.ai"
LINK_LIFETIME = dt.timedelta(hours=24)
DEFAULT_CATEGORIES = "conversations,projects,feedback,reflections,claude_code_cloud"
PARTIAL_SUFFIXES = (".crdownload", ".download", ".part", ".tmp")
POLL_SEC = 1.0
OPEN_GAP_SEC = 2.0
CLOCK_SLACK_SEC = 120

EXIT_OK, EXIT_BAD_MANIFEST, EXIT_EXPIRED, EXIT_MISSING = 0, 2, 3, 4


def find_manifest(downloads):
    """Newest export manifest in the downloads folder."""
    found = sorted(downloads.glob("*manifest*.json"), key=lambda p: p.stat().st_mtime, reverse=True)
    for path in found:
        try:
            if isinstance(json.loads(path.read_text(encoding="utf-8")).get("data_files"), list):
                return path
        except (OSError, ValueError, AttributeError):
            continue
    return None


def read_manifest(path):
    data = json.loads(Path(path).read_text(encoding="utf-8"))
    created = parse_time(data["created_at"])
    if created is None:
        raise ValueError("created_at is not a time")
    files = []
    for row in data["data_files"]:
        url = urlparse(str(row["export_url"]))
        if url.scheme != "https" or url.hostname != EXPORT_HOST:
            raise ValueError("a link in the manifest does not point to https://%s" % EXPORT_HOST)
        files.append({"category": str(row["category"]), "filename": str(row["filename"]),
                      "url": str(row["export_url"])})
    return created, files


def is_complete(path):
    """A download is done when no partial file sits next to it and the zip opens."""
    if path.is_dir():
        return any(path.rglob("*.json"))
    if any(path.with_name(path.name + suffix).exists() for suffix in PARTIAL_SUFFIXES):
        return False
    return path.suffix == ".json" or zipfile.is_zipfile(path)


def locate(downloads, item, not_before, single_part):
    """The downloaded file for one manifest entry, or None while it is not there yet.

    Browsers rename repeats ("name (1).zip") and Safari may unpack the zip and keep only
    its contents, so a folder or a bare conversations.json also counts.
    """
    stem = item["filename"].rsplit(".", 1)[0]
    candidates = list(downloads.glob(stem + "*.zip")) + [p for p in downloads.glob(stem + "*") if p.is_dir()]
    if item["category"] == "conversations" and single_part:
        candidates.append(downloads / "conversations.json")
    fresh = [p for p in candidates if p.exists() and p.stat().st_mtime >= not_before and is_complete(p)]
    return max(fresh, key=lambda p: p.stat().st_mtime) if fresh else None


def main():
    ap = argparse.ArgumentParser(description="Receive a claude.ai data export through the browser.")
    ap.add_argument("--manifest", help="export manifest JSON; default is the newest one in the downloads folder")
    ap.add_argument("--downloads", default=str(Path.home() / "Downloads"), help="the browser's downloads folder")
    ap.add_argument("--categories", default=DEFAULT_CATEGORIES, help="comma-separated export categories to get")
    ap.add_argument("--timeout", type=int, default=180, help="seconds to wait for the downloads")
    args = ap.parse_args()

    downloads = Path(args.downloads).expanduser()
    manifest = Path(args.manifest).expanduser() if args.manifest else find_manifest(downloads)
    if manifest is None or not manifest.is_file():
        print("no export manifest found in %s. Pass --manifest FILE." % downloads)
        return EXIT_BAD_MANIFEST
    try:
        created, files = read_manifest(manifest)
    except (OSError, ValueError, KeyError, TypeError) as err:
        print("cannot use manifest %s: %s" % (manifest, err))
        return EXIT_BAD_MANIFEST

    wanted_categories = {c.strip() for c in args.categories.split(",") if c.strip()}
    wanted = [f for f in files if f["category"] in wanted_categories]
    if not any(f["category"] == "conversations" for f in wanted):
        print("the manifest lists no conversations file; nothing to build a recap from.")
        return EXIT_BAD_MANIFEST

    not_before = created.timestamp() - CLOCK_SLACK_SEC
    single = sum(1 for f in wanted if f["category"] == "conversations") == 1
    found = {f["filename"]: locate(downloads, f, not_before, single) for f in wanted}
    to_open = [f for f in wanted if found[f["filename"]] is None]
    if to_open and dt.datetime.now(dt.timezone.utc) > created + LINK_LIFETIME:
        print("the export links expired at %s. Ask the user to request a new export "
              "(Settings > Privacy > Export data) and run this again with the new manifest."
              % (created + LINK_LIFETIME).astimezone().strftime("%Y-%m-%d %H:%M"))
        return EXIT_EXPIRED

    for item in to_open:
        print("opening in browser: %s" % item["filename"])
        webbrowser.open(item["url"])
        time.sleep(OPEN_GAP_SEC)

    deadline = time.monotonic() + args.timeout
    while any(path is None for path in found.values()) and time.monotonic() < deadline:
        time.sleep(POLL_SEC)
        for item in to_open:
            if found[item["filename"]] is None:
                found[item["filename"]] = locate(downloads, item, not_before, single)

    for name, path in found.items():
        print("%s: %s" % (name, path if path else "NOT RECEIVED"))
    ready = [str(path) for path in found.values() if path]
    if ready:
        print("inputs: " + " ".join('--input "%s"' % p for p in ready))
    missing = [name for name, path in found.items() if path is None]
    if not missing:
        return EXIT_OK
    print("not received: %s. The default browser must be logged in to claude.ai with the account "
          "that requested the export. If it showed a login page, log in and run this again. If it "
          "showed an error, the link was already used or expired and a new export is needed."
          % ", ".join(missing))
    conversations_missing = any(f["category"] == "conversations" and found[f["filename"]] is None for f in wanted)
    return EXIT_MISSING if conversations_missing else EXIT_OK


if __name__ == "__main__":
    sys.exit(main())
