"""Lightweight polling watch-folder monitor for instant background photo sorting."""
import time
from pathlib import Path

from .scanner import PHOTO_EXT, VIDEO_EXT

ALL_EXT = PHOTO_EXT | VIDEO_EXT


class WatchFolderMonitor:
    """Detects newly settled media files dropped into an inbox folder."""

    def __init__(self, folder, settle_seconds=1.5):
        self.folder = Path(folder)
        self.settle_seconds = settle_seconds
        self._seen_sizes = {}  # str(path) -> (size, first_seen_monotonic)
        self._processed = set()

    def seed_existing(self):
        """Mark already-present files so only newly arrived files trigger sorting."""
        if not self.folder.is_dir():
            return
        for entry in self.folder.iterdir():
            if entry.is_file() and entry.suffix.lower() in ALL_EXT:
                self._processed.add(str(entry).casefold())

    def poll(self):
        """Return list of newly arrived, settled file paths ready to be sorted."""
        if not self.folder.is_dir():
            return []
        now = time.monotonic()
        ready = []
        current_keys = set()
        for entry in self.folder.iterdir():
            try:
                if not entry.is_file() or entry.is_symlink():
                    continue
                if entry.suffix.lower() not in ALL_EXT:
                    continue
                key = str(entry).casefold()
                current_keys.add(key)
                if key in self._processed:
                    continue
                size = entry.stat().st_size
                prev = self._seen_sizes.get(key)
                if prev is None or prev[0] != size:
                    self._seen_sizes[key] = (size, now)
                elif now - prev[1] >= self.settle_seconds:
                    ready.append(entry)
                    self._processed.add(key)
                    self._seen_sizes.pop(key, None)
            except OSError:
                continue
        # Prune vanished entries
        for stale in list(self._seen_sizes):
            if stale not in current_keys:
                self._seen_sizes.pop(stale, None)
        return sorted(ready, key=lambda p: str(p).casefold())
