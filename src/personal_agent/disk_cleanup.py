"""Owner-approved cleanup of regenerable junk on the system drive: temp files, browser caches, crash dumps.

Only fixed folders are touched, never a path the agent passes in, so a wrong guess cannot reach owner files.
"""
import argparse
import os
import shutil
import subprocess
import time
from pathlib import Path

AGE_SECONDS = 86400  # newer files may still be in use by a running program
REPARSE_POINT = 0x400  # junctions and symlinks: never follow them out of a cleanup folder
BROWSERS = ('Google/Chrome/User Data', 'Microsoft/Edge/User Data', 'BraveSoftware/Brave-Browser/User Data',
            'Yandex/YandexBrowser/User Data')
CACHE_FOLDERS = ('Cache', 'Code Cache', 'GPUCache')
DOWNLOAD_MIN_BYTES = 100 * 1024 * 1024
DOWNLOAD_AGE_DAYS = 90
CATEGORIES = ('user-temp', 'windows-temp', 'crash-dumps', 'browser-cache', 'uv-cache', 'npm-cache')


def locations():
    local = Path(os.environ.get('LOCALAPPDATA') or Path.home() / 'AppData/Local')
    windows = Path(os.environ.get('SystemRoot') or r'C:\Windows')
    caches = [profile / name for browser in BROWSERS if (local / browser).is_dir()
              for profile in (local / browser).iterdir() if profile.is_dir()
              for name in CACHE_FOLDERS if (profile / name).is_dir()]
    return {'user-temp': [local / 'Temp'], 'windows-temp': [windows / 'Temp'],
            'crash-dumps': [local / 'CrashDumps'], 'browser-cache': caches,
            'uv-cache': [local / 'uv' / 'cache'], 'npm-cache': [local / 'npm-cache']}  # both refill on demand


def _is_link(path):
    try:
        info = os.lstat(path)
    except OSError:
        return True
    return bool(getattr(info, 'st_file_attributes', 0) & REPARSE_POINT) or os.path.islink(path)


def _walk(root):
    """Yield (path, stat, is_dir) under root without leaving it through links."""
    stack = [root]
    while stack:
        try:
            entries = list(os.scandir(stack.pop()))
        except OSError:
            continue
        for entry in entries:
            try:
                info = entry.stat(follow_symlinks=False)
            except OSError:
                continue
            if getattr(info, 'st_file_attributes', 0) & REPARSE_POINT or entry.is_symlink():
                continue
            is_dir = entry.is_dir(follow_symlinks=False)
            if is_dir:
                stack.append(entry.path)
            yield entry.path, info, is_dir


def _old_files(roots, cutoff):
    for root in roots:
        for path, info, is_dir in _walk(root):
            if not is_dir and info.st_mtime < cutoff:
                yield path, info.st_size


def recycle_bin_bytes():
    drive = Path(os.environ.get('SystemDrive', 'C:') + '\\')
    return sum(size for _, size in _old_files([drive / '$Recycle.Bin'], float('inf')))


def large_downloads():
    cutoff = time.time() - DOWNLOAD_AGE_DAYS * 86400
    rows = [(size, path) for path, size in _old_files([Path.home() / 'Downloads'], cutoff) if size >= DOWNLOAD_MIN_BYTES]
    return [{'path': path, 'bytes': size} for size, path in sorted(rows, reverse=True)[:15]]


def _disk():
    usage = shutil.disk_usage(os.environ.get('SystemDrive', 'C:') + '\\')
    return {'total': usage.total, 'free': usage.free}


def scan():
    cutoff = time.time() - AGE_SECONDS
    categories = {}
    for name, roots in locations().items():
        sizes = [size for _, size in _old_files(roots, cutoff)]
        categories[name] = {'files': len(sizes), 'bytes': sum(sizes)}
    categories['recycle-bin'] = {'bytes': recycle_bin_bytes()}
    return {'ok': True, 'disk': _disk(), 'categories': categories,
            'large_downloads': large_downloads(), 'note': 'Report only. Nothing was deleted.'}


def _remove_empty_dirs(root):
    dirs = [path for path, _, is_dir in _walk(root) if is_dir]
    for path in sorted(dirs, key=len, reverse=True):
        try:
            os.rmdir(path)
        except OSError:
            pass


def clean(categories):
    cutoff = time.time() - AGE_SECONDS
    found = locations()
    freed = {}
    for name in categories:
        if name == 'recycle-bin':
            size = recycle_bin_bytes()
            drive = os.environ.get('SystemDrive', 'C:')[0]  # the scan measured only this drive's bin
            subprocess.run(['powershell', '-NoProfile', '-Command',
                            f'Clear-RecycleBin -DriveLetter {drive} -Force -ErrorAction SilentlyContinue'],
                           capture_output=True, timeout=300, creationflags=getattr(subprocess, 'CREATE_NO_WINDOW', 0))
            freed[name] = {'bytes': size}
            continue
        files = total = 0
        for root in found.get(name, []):
            if _is_link(root):
                continue
            real_root = os.path.realpath(root)
            for path, size in list(_old_files([root], cutoff)):
                # Re-check right before deleting: a folder swapped for a junction after the walk must not lead outside.
                if os.path.commonpath([os.path.realpath(path), real_root]) != real_root:
                    continue
                try:
                    os.remove(path)
                except OSError:  # locked or protected: skip it, cleanup is best effort
                    continue
                files += 1
                total += size
            _remove_empty_dirs(root)
        freed[name] = {'files': files, 'bytes': total}
    return {'ok': True, 'freed': freed, 'disk': _disk()}


def command(argv):
    parser = argparse.ArgumentParser(prog='a01 disk')
    actions = parser.add_subparsers(dest='action', required=True)
    actions.add_parser('scan')
    actions.add_parser('clean').add_argument('--category', action='append', required=True,
                                             choices=[*CATEGORIES, 'recycle-bin'])
    options = parser.parse_args(argv)
    return scan() if options.action == 'scan' else clean(options.category)
