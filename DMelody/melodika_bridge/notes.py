from __future__ import annotations

import math

NOTE_NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def frequency_to_midi(frequency: float) -> float:
    if frequency <= 0 or not math.isfinite(frequency):
        raise ValueError("Frekans pozitif ve sonlu olmalıdır.")
    return 69.0 + 12.0 * math.log2(frequency / 440.0)


def midi_to_note(midi_number: int) -> str:
    if not 0 <= midi_number <= 127:
        raise ValueError("MIDI nota numarası 0-127 aralığında olmalıdır.")
    name = NOTE_NAMES[midi_number % 12]
    octave = (midi_number // 12) - 1
    return f"{name}{octave}"


def frequency_to_note(frequency: float, max_cents: float = 60.0) -> tuple[str, float] | None:
    """Return nearest equal-tempered note and cents offset, or None if out of tune."""
    if frequency <= 0 or not math.isfinite(frequency):
        return None
    midi_float = frequency_to_midi(frequency)
    midi_note = int(round(midi_float))
    if not 0 <= midi_note <= 127:
        return None
    cents = (midi_float - midi_note) * 100.0
    if abs(cents) > max_cents:
        return None
    return midi_to_note(midi_note), cents
