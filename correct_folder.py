#!/usr/bin/env python3
# Author:
# Bhushan Kamble
# Permission is hereby granted, free of charge, to any person obtaining
# a copy of this software and associated documentation files (the
# "Software"), to deal in the Software without restriction, including
# without limitation the rights to use, copy, modify, merge, publish,
# distribute, sublicense, and/or sell copies of the Software, and to
# permit persons to whom the Software is furnished to do so, subject to
# the following conditions:
# 
# The above copyright notice and this permission notice shall be
# included in all copies or substantial portions of the Software.
# 
# THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND,
# EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
# MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
# NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE
# LIABLE FOR ANY CLAIM, DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION
# OF CONTRACT, TORT OR OTHERWISE, ARISING FROM, OUT OF OR IN CONNECTION
# WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

"""
MP3 Metadata Corrector - Automated Folder Scanner & Tag Corrector
Recursively or flatly scans a folder for .mp3 tracks and automatically fixes
metadata, tags, and album artwork using mp3corrector.exe.
"""

import os
import sys
import json
import shutil
import argparse
import subprocess
from pathlib import Path
from typing import Optional, List, Dict, Any


def find_corrector_exe(custom_path: Optional[str] = None) -> Optional[Path]:
    """Finds and validates the mp3corrector executable across installed and build locations."""
    candidates = []

    # 1. Custom user override or env var
    if custom_path:
        candidates.append(Path(custom_path))
    if os.environ.get("MP3CORRECTOR_EXE"):
        candidates.append(Path(os.environ["MP3CORRECTOR_EXE"]))

    # 2. Installed directory (Program Files)
    candidates.append(Path(r"C:\Program Files\MP3 Metadata Corrector\mp3corrector.exe"))

    # 3. User local appdata install
    local_app_data = os.environ.get("LOCALAPPDATA")
    if local_app_data:
        candidates.append(Path(local_app_data) / "Programs" / "Mp3MetadataCorrector" / "mp3corrector.exe")

    # 4. Next to this script
    script_dir = Path(__file__).resolve().parent
    candidates.append(script_dir / "mp3corrector.exe")

    # 5. Local build output
    candidates.append(script_dir / "Mp3MetadataCorrector.Cli" / "bin" / "Release" / "net10.0" / "mp3corrector.exe")

    # 6. System PATH lookup
    path_which = shutil.which("mp3corrector") or shutil.which("mp2corrector")
    if path_which:
        candidates.append(Path(path_which))

    for candidate in candidates:
        if candidate.is_file() and validate_exe(candidate):
            return candidate

    return None


def validate_exe(exe_path: Path) -> bool:
    """Verifies that the target executable runs properly and responds to --version."""
    try:
        proc = subprocess.run(
            [str(exe_path), "--version"],
            capture_output=True,
            text=True,
            timeout=5
        )
        return proc.returncode == 0
    except Exception:
        return False


def scan_audio_files(folder_path: Path, recursive: bool = False) -> List[Path]:
    """Scans for all MP3 files within the specified folder."""
    if not folder_path.is_dir():
        return []

    pattern = "**/*.mp3" if recursive else "*.mp3"
    files = sorted(folder_path.glob(pattern), key=lambda p: p.name.lower())
    return [f for f in files if f.is_file()]


def correct_track(exe_path: Path, file_path: Path, rename: bool, dry_run: bool, no_art: bool, provider: str) -> Dict[str, Any]:
    """Runs mp3corrector auto-fix on a single audio file and parses the structured JSON output."""
    cmd = [str(exe_path), "auto-fix", str(file_path), "--json", "--provider", provider]
    if rename:
        cmd.append("--rename")
    if dry_run:
        cmd.append("--dry-run")
    if no_art:
        cmd.append("--no-art")

    try:
        proc = subprocess.run(
            cmd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            errors="replace",
            timeout=60
        )
        stdout = proc.stdout.strip()
        if stdout:
            try:
                data = json.loads(stdout)
                if isinstance(data, list) and len(data) > 0:
                    return data[0]
                elif isinstance(data, dict):
                    return data
            except json.JSONDecodeError:
                pass

        if proc.returncode == 0:
            return {"file": str(file_path), "status": "updated"}
        else:
            return {"file": str(file_path), "status": "error", "error": proc.stderr.strip() or stdout}
    except Exception as ex:
        return {"file": str(file_path), "status": "error", "error": str(ex)}


def main():
    parser = argparse.ArgumentParser(
        description="Automated MP3 Metadata Corrector - scans a folder and corrects tags & album artwork using mp3corrector.exe."
    )
    parser.add_argument("folder", nargs="?", default="", help="Path to the folder containing MP3 files.")
    parser.add_argument("--exe", "-e", dest="exe_path", default=None, help="Explicit path to mp3corrector.exe.")
    parser.add_argument("--rename", "-r", action="store_true", help="Rename files cleanly to 'Artist - Title.mp3'.")
    parser.add_argument("--recursive", action="store_true", help="Scan subdirectories recursively.")
    parser.add_argument("--dry-run", "-d", action="store_true", help="Simulate searches and matches without modifying files.")
    parser.add_argument("--no-art", action="store_true", help="Skip downloading and embedding cover artwork.")
    parser.add_argument("--provider", default="All", choices=["All", "iTunes", "MusicBrainz"], help="Metadata provider to search (default: All).")

    args = parser.parse_args()

    print("=" * 75)
    print("🎵  MP3 METADATA CORRECTOR - AUTOMATED FOLDER SCANNER")
    print("=" * 75)

    # 1. Locate executable
    corrector_exe = find_corrector_exe(args.exe_path)
    if not corrector_exe:
        print("\n❌ Error: Could not locate a working 'mp3corrector.exe' executable.")
        print("Checked paths:")
        print("  - C:\\Program Files\\MP3 Metadata Corrector\\mp3corrector.exe")
        print("  - %LOCALAPPDATA%\\Programs\\Mp3MetadataCorrector\\mp3corrector.exe")
        print("  - System PATH")
        print("\nPlease specify the path manually with: --exe \"C:\\path\\to\\mp3corrector.exe\"")
        sys.exit(1)

    print(f"🔧 Using engine: {corrector_exe}")

    # 2. Get target directory
    folder_str = args.folder.strip()
    if not folder_str:
        folder_str = input("\n📂 Enter target folder path containing MP3 files: ").strip().strip('"')

    folder_path = Path(folder_str).resolve()
    if not folder_path.is_dir():
        print(f"\n❌ Error: Directory does not exist: {folder_path}")
        sys.exit(1)

    # 3. Scan files
    print(f"\n🔍 Scanning: {folder_path} {'(recursive)' if args.recursive else '(top-level only)'}...")
    mp3_files = scan_audio_files(folder_path, recursive=args.recursive)

    if not mp3_files:
        print(f"⚠️  No .mp3 files found in '{folder_path}'.")
        sys.exit(0)

    total_files = len(mp3_files)
    print(f"Found {total_files} MP3 track(s) to process.\n")

    # 4. Process files
    success_count = 0
    skipped_count = 0
    error_count = 0

    for idx, file_path in enumerate(mp3_files, start=1):
        rel_name = file_path.name
        pct = (idx / total_files) * 100
        print(f"[{idx}/{total_files}] ({pct:5.1f}%) Processing: '{rel_name}'...")

        result = correct_track(
            exe_path=corrector_exe,
            file_path=file_path,
            rename=args.rename,
            dry_run=args.dry_run,
            no_art=args.no_art,
            provider=args.provider
        )

        status = result.get("status", "unknown")
        matched = result.get("matched", {})

        if status in ("updated", "dry_run"):
            title = matched.get("title", "N/A")
            artist = matched.get("artist", "N/A")
            album = matched.get("album", "N/A")
            year = matched.get("year", "")
            year_str = f" ({year})" if year else ""
            source = matched.get("source", "Online")

            prefix = "[DRY-RUN]" if args.dry_run else "[SUCCESS]"
            print(f"  {prefix} Matched: \"{title}\" by {artist}")
            print(f"           Album: {album}{year_str} [{source}]")
            if result.get("renamedTo"):
                print(f"           Renamed to: {Path(result['renamedTo']).name}")
            success_count += 1

        elif status == "no_match_found":
            query = result.get("query", "")
            print(f"  [SKIPPED] No online match found for query: \"{query}\"")
            skipped_count += 1

        else:
            err = result.get("error", "Unknown error")
            print(f"  [FAILED] Error: {err}")
            error_count += 1

        print()

    # 5. Final summary
    print("=" * 75)
    print("📊 BATCH PROCESSING COMPLETE")
    print(f"  Total Tracks Scanned : {total_files}")
    print(f"  Successfully Corrected: {success_count}")
    print(f"  Skipped (No Match)   : {skipped_count}")
    print(f"  Failed / Errors      : {error_count}")
    print("=" * 75)


if __name__ == "__main__":
    main()
