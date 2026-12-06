#!/usr/bin/env python3

from __future__ import annotations

import argparse
import configparser
import fnmatch
import os
import shlex
import subprocess
import sys
from pathlib import Path


def run(cmd: list[str], *, capture_output: bool = False, text: bool = True) -> str:
    result = subprocess.run(
        cmd,
        check=True,
        capture_output=capture_output,
        text=text,
    )
    return result.stdout if capture_output else ""


def clear_line() -> None:
    width = os.get_terminal_size().columns if sys.stdout.isatty() else 80
    print("\r" + " " * (width - 1) + "\r", end="", flush=True)


def status_line(message: str) -> None:
    clear_line()
    print(f"\r{message}", end="", flush=True)


def adb_shell(command: str, *, capture_output: bool = False) -> str:
    return run(["adb", "shell", command], capture_output=capture_output)


def adb_run_as(package: str, command: str, *, capture_output: bool = False) -> str:
    quoted = shlex.quote(command)
    return adb_shell(f"run-as {shlex.quote(package)} sh -c {quoted}", capture_output=capture_output)


def list_connected_devices() -> list[str]:
    try:
        output = run(["adb", "devices"], capture_output=True)
    except (FileNotFoundError, subprocess.CalledProcessError) as exc:
        print(f"Failed to run adb: {exc}", file=sys.stderr)
        return []

    devices = []
    for line in output.splitlines()[1:]:
        line = line.strip()
        if not line:
            continue
        parts = line.split()
        if len(parts) >= 2 and parts[1] == "device":
            devices.append(parts[0])
    return devices


def is_app_installed(package: str) -> bool:
    try:
        output = run(["adb", "shell", "pm", "path", package], capture_output=True).strip()
    except subprocess.CalledProcessError:
        return False
    return output.startswith("package:")


def resolve_app_dir(package: str) -> str | None:
    try:
        home = adb_run_as(package, "pwd", capture_output=True).strip()
    except subprocess.CalledProcessError:
        return None
    if not home:
        return None
    return f"{home.rstrip('/')}/files/app"


def parse_buildozer_package(spec_path: Path) -> str | None:
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(spec_path, encoding="utf-8")

    package_domain = parser.get("app", "package.domain", fallback=None)
    package_name = parser.get("app", "package.name", fallback=None)
    if package_domain and package_name:
        return f"{package_domain}.{package_name}"
    return None


def parse_buildozer_source(
    spec_path: Path,
) -> tuple[Path, set[str], set[str], set[str], set[str]]:
    parser = configparser.ConfigParser(interpolation=None)
    parser.read(spec_path, encoding="utf-8")

    source_dir = Path("src")
    include_exts: set[str] = set()
    exclude_dirs: set[str] = set()
    exclude_patterns: set[str] = set()
    exclude_exts: set[str] = set()

    source_value = parser.get("app", "source.dir", fallback="src").strip()
    if source_value:
        source_dir = Path(source_value)

    include_value = parser.get("app", "source.include_exts", fallback="").strip()
    if include_value:
        include_exts.update(
            part.strip().lstrip(".") for part in include_value.split(",") if part.strip()
        )

    exclude_dirs_value = parser.get("app", "source.exclude_dirs", fallback="").strip()
    if exclude_dirs_value:
        exclude_dirs.update(part.strip() for part in exclude_dirs_value.split(",") if part.strip())

    exclude_patterns_value = parser.get("app", "source.exclude_patterns", fallback="").strip()
    if exclude_patterns_value:
        exclude_patterns.update(
            part.strip() for part in exclude_patterns_value.split(",") if part.strip()
        )

    exclude_exts_value = parser.get("app", "source.exclude_exts", fallback="").strip()
    if exclude_exts_value:
        exclude_exts.update(
            part.strip().lstrip(".") for part in exclude_exts_value.split(",") if part.strip()
        )

    return source_dir, include_exts, exclude_dirs, exclude_patterns, exclude_exts


def remote_file_size(package: str, remote_path: str) -> int | None:
    cmd = f"stat -c %s {shlex.quote(remote_path)}"
    try:
        output = adb_run_as(package, cmd, capture_output=True).strip()
    except subprocess.CalledProcessError:
        return None
    try:
        return int(output)
    except ValueError:
        return None


def remote_file_sizes(package: str, remote_root: str) -> dict[str, int]:
    cmd = f"cd {shlex.quote(remote_root)} && du -ab ."
    try:
        output = adb_run_as(package, cmd, capture_output=True)
    except subprocess.CalledProcessError:
        return {}

    sizes: dict[str, int] = {}
    for line in output.splitlines():
        if "\t" not in line:
            continue
        size_text, rel_path = line.split("\t", 1)
        rel_path = rel_path.lstrip("./")
        try:
            sizes[rel_path] = int(size_text.strip())
        except ValueError:
            continue
    return sizes


def ensure_remote_dir(package: str, remote_dir: str) -> None:
    adb_run_as(package, f"mkdir -p {shlex.quote(remote_dir)}")


def push_file(package: str, src: Path, dest: str) -> None:
    tmp_name = f"/data/local/tmp/{src.name}.{os.getpid()}"
    subprocess.run(
        ["adb", "push", str(src), tmp_name],
        check=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    remote_dir = str(Path(dest).parent)
    ensure_remote_dir(package, remote_dir)
    adb_run_as(
        package,
        " && ".join(
            [
                f"cp {shlex.quote(tmp_name)} {shlex.quote(dest)}",
                f"chmod 644 {shlex.quote(dest)}",
            ]
        ),
    )
    run(["adb", "shell", "rm", "-f", tmp_name])


def is_excluded(
    rel_path: str,
    include_exts: set[str],
    exclude_dirs: set[str],
    exclude_patterns: set[str],
    exclude_exts: set[str],
) -> bool:
    rel_parts = Path(rel_path).parts
    if any(part.startswith(".") or part in exclude_dirs for part in rel_parts[:-1]):
        return True
    if any(fnmatch.fnmatch(rel_path, pattern) for pattern in exclude_patterns):
        return True
    suffix = Path(rel_path).suffix.lstrip(".")
    if include_exts and suffix not in include_exts:
        return True
    if suffix in exclude_exts:
        return True
    return False


def push_tree(
    package: str,
    source_dir: Path,
    app_dir: str,
    include_exts: set[str],
    exclude_dirs: set[str],
    exclude_patterns: set[str],
    exclude_exts: set[str],
) -> None:

    source_files = []

    for root, dirs, files in os.walk(source_dir):
        dirs[:] = [d for d in dirs if not d.startswith(".")]

        for f in files:
            path = Path(root) / f
            rel = path.relative_to(source_dir).as_posix()

            if not is_excluded(
                rel,
                include_exts,
                exclude_dirs,
                exclude_patterns,
                exclude_exts,
            ):
                source_files.append(path)

    remote_sizes = remote_file_sizes(package, app_dir)
    if not remote_sizes:
        print(
            "Warning: remote size scan returned no files; all non-matching files will be pushed.",
            file=sys.stderr,
        )
    total = len(source_files)
    pushed = 0
    skipped = 0

    for idx, src in enumerate(source_files, start=1):
        rel = src.relative_to(source_dir).as_posix()
        remote_path = f"{app_dir.rstrip('/')}/{rel}"
        local_size = src.stat().st_size
        remote_size = remote_sizes.get(rel)

        if remote_size is not None and remote_size == local_size:
            skipped += 1
            status_line(f"[{idx}/{total}] skip  {rel}")
            continue

        status_line(f"[{idx}/{total}] push  {rel}")
        push_file(package, src, remote_path)
        remote_sizes[rel] = local_size
        pushed += 1

    clear_line()
    print(f"Done. pushed={pushed} skipped={skipped} total={total}")


def force_stop(package: str) -> None:
    run(["adb", "shell", "am", "force-stop", package])


def start_app(package: str, entrypoint: str) -> None:
    run(
        [
            "adb",
            "shell",
            "am",
            "start",
            "-n",
            f"{package}/{entrypoint}",
            "-a",
            entrypoint,
        ]
    )


def main() -> int:
    parser = argparse.ArgumentParser(
        description="Sync files into an Android app private directory over adb run-as."
    )
    parser.add_argument(
        "-r", "--restart", action="store_true", help="Restart the app after syncing"
    )
    args = parser.parse_args()

    spec_path = Path("buildozer.spec")
    if not spec_path.is_file():
        print("buildozer.spec not found in the current directory.", file=sys.stderr)
        return 1

    devices = list_connected_devices()
    if not devices:
        print("No adb device connected.", file=sys.stderr)
        return 1

    source_root, include_exts, exclude_dirs, exclude_patterns, exclude_exts = (
        parse_buildozer_source(spec_path)
    )
    source_dir = source_root.expanduser().resolve()
    if not source_dir.is_dir():
        print(f"Directory '{source_dir}' does not exist.", file=sys.stderr)
        return 1

    package_name = parse_buildozer_package(spec_path)
    if not package_name:
        print("Could not determine package name from buildozer.spec.", file=sys.stderr)
        return 1

    if not is_app_installed(package_name):
        print(
            f"App package '{package_name}' is not installed on the connected device.",
            file=sys.stderr,
        )
        return 1

    app_dir = resolve_app_dir(package_name)
    if not app_dir:
        print(
            f"Failed to resolve app directory with run-as for '{package_name}'.",
            file=sys.stderr,
        )
        print(
            "The app may not be debuggable, or run-as may be unavailable.",
            file=sys.stderr,
        )
        return 1

    print(f"Package: {package_name}")
    print(f"Target:  {app_dir}")
    print(f"Source:  {source_dir}")
    if exclude_dirs or exclude_patterns or exclude_exts:
        print(f"Include ext: {sorted(include_exts)}")
        print(f"Skip dirs: {sorted(exclude_dirs)}")
        print(f"Skip pat:  {sorted(exclude_patterns)}")
        print(f"Skip ext:  {sorted(exclude_exts)}")

    if args.restart:
        print(f"Stopping {package_name}...")
        force_stop(package_name)

    push_tree(
        package_name,
        source_dir,
        app_dir,
        include_exts,
        exclude_dirs,
        exclude_patterns,
        exclude_exts,
    )

    if args.restart:
        print("Restarting app...")
        entrypoint = "org.kivy.android.PythonActivity"
        start_app(package_name, entrypoint)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
