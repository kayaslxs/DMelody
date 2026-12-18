from __future__ import annotations

import unittest

from melodika_bridge.note_state import NoteStateTracker


class FakeClock:
    def __init__(self) -> None:
        self.value = 0.0

    def __call__(self) -> float:
        return self.value

    def advance(self, seconds: float) -> None:
        self.value += seconds


class NoteStateTrackerTests(unittest.TestCase):
    def test_note_stays_active_during_short_detection_dropout(self) -> None:
        clock = FakeClock()
        changes: list[str | None] = []
        tracker = NoteStateTracker(attack_frames=2, release_ms=100, on_note_change=changes.append, clock=clock)

        tracker.update("C4")
        tracker.update("C4")
        self.assertEqual(tracker.current_note, "C4")

        tracker.update(None)
        clock.advance(0.060)
        tracker.update(None)
        self.assertEqual(tracker.current_note, "C4")
        self.assertEqual(changes, ["C4"])

        tracker.update("C4")
        self.assertEqual(tracker.current_note, "C4")
        self.assertEqual(changes, ["C4"])

    def test_note_releases_after_release_timeout(self) -> None:
        clock = FakeClock()
        changes: list[str | None] = []
        tracker = NoteStateTracker(attack_frames=2, release_ms=100, on_note_change=changes.append, clock=clock)

        tracker.update("A4")
        tracker.update("A4")
        tracker.update(None)
        clock.advance(0.099)
        tracker.update(None)
        self.assertEqual(tracker.current_note, "A4")

        clock.advance(0.002)
        tracker.update(None)
        self.assertIsNone(tracker.current_note)
        self.assertEqual(changes, ["A4", None])

    def test_note_change_switches_active_note_without_release_gap(self) -> None:
        changes: list[str | None] = []
        tracker = NoteStateTracker(attack_frames=2, release_ms=100, on_note_change=changes.append)

        tracker.update("C4")
        tracker.update("C4")
        tracker.update("D4")
        tracker.update("D4")

        self.assertEqual(tracker.current_note, "D4")
        self.assertEqual(changes, ["C4", "D4"])

    def test_force_release_is_immediate(self) -> None:
        changes: list[str | None] = []
        tracker = NoteStateTracker(attack_frames=1, release_ms=100, on_note_change=changes.append)
        tracker.update("E4")
        tracker.force_release()
        self.assertIsNone(tracker.current_note)
        self.assertEqual(changes, ["E4", None])


if __name__ == "__main__":
    unittest.main()
