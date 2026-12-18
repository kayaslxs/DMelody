from __future__ import annotations

import threading
import time
from typing import Callable


class NoteStateTracker:
    """Debounce note changes and tolerate brief pitch-detection dropouts.

    The currently active note remains active for ``release_ms`` after the last
    valid detection. This prevents a single unstable audio frame from releasing
    the mapped keyboard key while the musician is still holding a note.
    """

    def __init__(
        self,
        attack_frames: int,
        release_ms: float,
        on_note_change: Callable[[str | None], None] | None = None,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        if attack_frames < 1:
            raise ValueError("attack_frames en az 1 olmalıdır.")
        if release_ms < 0:
            raise ValueError("release_ms negatif olamaz.")

        self.attack_frames = int(attack_frames)
        self.release_seconds = float(release_ms) / 1000.0
        self.on_note_change = on_note_change
        self._clock = clock
        self._lock = threading.Lock()
        self._current_note: str | None = None
        self._candidate_note: str | None = None
        self._candidate_count = 0
        self._invalid_since: float | None = None

    @property
    def current_note(self) -> str | None:
        with self._lock:
            return self._current_note

    def update(self, detected_note: str | None) -> None:
        changed_to: str | None | object = _UNCHANGED
        now = self._clock()

        with self._lock:
            if detected_note is None:
                self._candidate_note = None
                self._candidate_count = 0

                if self._current_note is not None:
                    if self._invalid_since is None:
                        self._invalid_since = now
                    elif now - self._invalid_since >= self.release_seconds:
                        self._current_note = None
                        self._invalid_since = None
                        changed_to = None
            else:
                self._invalid_since = None
                if detected_note == self._candidate_note:
                    self._candidate_count += 1
                else:
                    self._candidate_note = detected_note
                    self._candidate_count = 1

                if (
                    self._candidate_count >= self.attack_frames
                    and self._current_note != detected_note
                ):
                    self._current_note = detected_note
                    changed_to = detected_note

        if changed_to is not _UNCHANGED and self.on_note_change is not None:
            self.on_note_change(changed_to)  # type: ignore[arg-type]

    def force_release(self) -> None:
        """Immediately clear the active note, e.g. when stopping the engine."""
        changed = False
        with self._lock:
            if self._current_note is not None:
                self._current_note = None
                changed = True
            self._candidate_note = None
            self._candidate_count = 0
            self._invalid_since = None

        if changed and self.on_note_change is not None:
            self.on_note_change(None)


_UNCHANGED = object()
