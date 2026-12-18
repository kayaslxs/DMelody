from __future__ import annotations

import math

import numpy as np


class YinPitchDetector:
    """YIN-style monophonic pitch detector using NumPy FFT autocorrelation."""

    def __init__(
        self,
        sample_rate: int,
        frame_size: int = 2048,
        min_frequency: float = 180.0,
        max_frequency: float = 1500.0,
        yin_threshold: float = 0.18,
    ) -> None:
        if sample_rate <= 0:
            raise ValueError("sample_rate pozitif olmalıdır.")
        if frame_size < 512:
            raise ValueError("frame_size en az 512 olmalıdır.")
        if min_frequency <= 0 or max_frequency <= min_frequency:
            raise ValueError("Frekans aralığı geçersiz.")
        self.sample_rate = int(sample_rate)
        self.frame_size = int(frame_size)
        self.min_tau = max(2, int(self.sample_rate / max_frequency))
        self.max_tau = min(self.frame_size // 2, int(math.ceil(self.sample_rate / min_frequency)))
        self.yin_threshold = float(yin_threshold)
        self.fft_size = 1 << (2 * self.frame_size - 1).bit_length()
        self._lags = np.arange(1, self.max_tau + 1, dtype=np.float64)

    def detect(self, frame: np.ndarray) -> tuple[float, float] | None:
        """Return (frequency_hz, confidence) or None for silence/uncertain audio."""
        if frame.size != self.frame_size:
            raise ValueError(f"Beklenen kare boyutu {self.frame_size}, gelen {frame.size}.")

        signal = np.asarray(frame, dtype=np.float64)
        signal = signal - np.mean(signal)
        rms = float(np.sqrt(np.mean(signal * signal)))
        if not math.isfinite(rms) or rms < 1e-7:
            return None

        # Linear autocorrelation via zero-padded FFT.
        spectrum = np.fft.rfft(signal, n=self.fft_size)
        autocorrelation = np.fft.irfft(spectrum * np.conjugate(spectrum), n=self.fft_size)
        autocorrelation = autocorrelation[: self.max_tau + 1]

        squared = signal * signal
        energy_prefix = np.empty(self.frame_size + 1, dtype=np.float64)
        energy_prefix[0] = 0.0
        np.cumsum(squared, out=energy_prefix[1:])
        total_energy = energy_prefix[-1]

        # Difference function: sum((x[j] - x[j + tau]) ** 2).
        tau = self._lags.astype(np.int64)
        difference = (
            energy_prefix[self.frame_size - tau]
            + total_energy
            - energy_prefix[tau]
            - 2.0 * autocorrelation[1 : self.max_tau + 1]
        )
        np.maximum(difference, 0.0, out=difference)

        cumulative = np.cumsum(difference)
        cmndf = difference * self._lags / (cumulative + 1e-12)

        search_start = self.min_tau - 1
        region = cmndf[search_start:]
        below = np.flatnonzero(region < self.yin_threshold)
        if below.size == 0:
            return None

        period_index = search_start + int(below[0])
        period = period_index + 1  # cmndf[0] corresponds to lag 1

        # Walk down to the local minimum after the first threshold crossing.
        while period < self.max_tau:
            current = cmndf[period - 1]
            following = cmndf[period]
            if following >= current:
                break
            period += 1

        confidence = float(1.0 - cmndf[period - 1])
        if confidence < 0.0:
            confidence = 0.0

        # Parabolic interpolation improves frequency precision between FFT-free lags.
        if 1 < period < self.max_tau:
            left = float(cmndf[period - 2])
            center = float(cmndf[period - 1])
            right = float(cmndf[period])
            denominator = left - 2.0 * center + right
            if abs(denominator) > 1e-12:
                offset = 0.5 * (left - right) / denominator
                period_refined = period + max(-0.5, min(0.5, offset))
            else:
                period_refined = float(period)
        else:
            period_refined = float(period)

        frequency = self.sample_rate / period_refined
        if not math.isfinite(frequency):
            return None
        return float(frequency), confidence
