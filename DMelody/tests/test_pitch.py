from __future__ import annotations

import unittest

import numpy as np

from melodika_bridge.notes import frequency_to_note
from melodika_bridge.pitch import YinPitchDetector


class PitchDetectorTests(unittest.TestCase):
    def test_note_conversion(self) -> None:
        self.assertEqual(frequency_to_note(440.0)[0], "A4")
        self.assertEqual(frequency_to_note(261.6256)[0], "C4")

    def test_detects_common_melodica_notes(self) -> None:
        sample_rate = 44100
        frame_size = 2048
        detector = YinPitchDetector(
            sample_rate=sample_rate,
            frame_size=frame_size,
            min_frequency=180,
            max_frequency=1500,
            yin_threshold=0.18,
        )
        time_axis = np.arange(frame_size, dtype=np.float64) / sample_rate
        for expected_frequency in (261.6256, 440.0, 659.2551):
            with self.subTest(frequency=expected_frequency):
                fundamental = np.sin(2.0 * np.pi * expected_frequency * time_axis)
                second_harmonic = 0.35 * np.sin(4.0 * np.pi * expected_frequency * time_axis)
                frame = 0.25 * (fundamental + second_harmonic)
                result = detector.detect(frame)
                self.assertIsNotNone(result)
                detected_frequency, confidence = result
                self.assertGreater(confidence, 0.82)
                cents = abs(1200.0 * np.log2(detected_frequency / expected_frequency))
                self.assertLess(cents, 10.0)

    def test_silence_is_not_a_note(self) -> None:
        detector = YinPitchDetector(sample_rate=44100, frame_size=2048)
        self.assertIsNone(detector.detect(np.zeros(2048, dtype=np.float32)))


if __name__ == "__main__":
    unittest.main()
