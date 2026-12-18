from __future__ import annotations

import queue
import threading
from typing import Callable

import numpy as np
import sounddevice as sd

from .notes import frequency_to_note
from .note_state import NoteStateTracker
from .pitch import YinPitchDetector


class AudioEngine:
    """Capture microphone audio and publish stable monophonic note changes."""

    def __init__(
        self,
        config: dict,
        device: int | None = None,
        on_note_change: Callable[[str | None], None] | None = None,
    ) -> None:
        self.config = config
        self.device = device
        self.on_note_change = on_note_change
        self.sample_rate = 0
        self._stream: sd.InputStream | None = None
        self._audio_queue: queue.Queue[np.ndarray] = queue.Queue(maxsize=24)
        self._worker: threading.Thread | None = None
        self._stop_event = threading.Event()
        self._worker_error: Exception | None = None
        self._last_status = ""

        self.hop_size = int(config["hop_size"])
        self.frame_size = int(config["frame_size"])
        self.rms_threshold = float(config["rms_threshold"])
        self.confidence_threshold = float(config["confidence_threshold"])
        self._note_state = NoteStateTracker(
            attack_frames=int(config["attack_frames"]),
            release_ms=float(config["release_ms"]),
            on_note_change=self.on_note_change,
        )
        self.max_note_cents = float(config["max_note_cents"])

    @property
    def current_note(self) -> str | None:
        return self._note_state.current_note

    def start(self) -> None:
        if self._stream is not None:
            raise RuntimeError("Ses motoru zaten başlatılmış.")

        if self.device is None:
            device_info = sd.query_devices(kind="input")
        else:
            device_info = sd.query_devices(self.device, "input")

        configured_rate = int(self.config.get("sample_rate", 0))
        if configured_rate > 0:
            self.sample_rate = configured_rate
        else:
            self.sample_rate = int(round(float(device_info["default_samplerate"])))

        detector = YinPitchDetector(
            sample_rate=self.sample_rate,
            frame_size=self.frame_size,
            min_frequency=float(self.config["min_frequency"]),
            max_frequency=float(self.config["max_frequency"]),
            yin_threshold=float(self.config["yin_threshold"]),
        )
        self._detector = detector
        self._window = np.zeros(self.frame_size, dtype=np.float32)

        self._worker = threading.Thread(target=self._process_audio, name="PitchWorker", daemon=True)
        self._worker.start()
        try:
            self._stream = sd.InputStream(
                device=self.device,
                channels=1,
                samplerate=self.sample_rate,
                blocksize=self.hop_size,
                dtype="float32",
                latency=self.config.get("latency", "low"),
                callback=self._audio_callback,
            )
            self._stream.start()
        except Exception:
            self._stop_event.set()
            if self._stream is not None:
                try:
                    self._stream.stop()
                except Exception:
                    pass
                try:
                    self._stream.close()
                except Exception:
                    pass
                self._stream = None
            if self._worker is not None:
                self._worker.join(timeout=1.0)
            self._worker = None
            raise

    def stop(self) -> None:
        self._stop_event.set()
        stream = self._stream
        self._stream = None
        if stream is not None:
            try:
                stream.stop()
            except Exception:
                pass
            try:
                stream.close()
            except Exception:
                pass
        if self._worker is not None:
            self._worker.join(timeout=2.0)
            self._worker = None
        self._note_state.force_release()

    def _audio_callback(self, indata, frames, time_info, status) -> None:
        if status:
            self._last_status = str(status)
        chunk = indata[:, 0].copy()
        try:
            self._audio_queue.put_nowait(chunk)
        except queue.Full:
            # Prefer fresh audio over delayed audio; never block PortAudio's callback.
            try:
                self._audio_queue.get_nowait()
            except queue.Empty:
                pass
            try:
                self._audio_queue.put_nowait(chunk)
            except queue.Full:
                pass

    def _process_audio(self) -> None:
        filled = 0
        while not self._stop_event.is_set():
            try:
                chunk = self._audio_queue.get(timeout=0.05)
            except queue.Empty:
                continue

            if chunk.size != self.hop_size:
                # PortAudio normally honours the fixed block size; tolerate unusual host callbacks.
                if chunk.size > self.frame_size:
                    chunk = chunk[-self.frame_size :]
                self._window[:-chunk.size] = self._window[chunk.size :]
                self._window[-chunk.size :] = chunk
                filled = min(self.frame_size, filled + chunk.size)
            else:
                self._window[:-self.hop_size] = self._window[self.hop_size :]
                self._window[-self.hop_size :] = chunk
                filled = min(self.frame_size, filled + self.hop_size)

            if filled < self.frame_size:
                continue

            frame = self._window
            signal_rms = float(np.sqrt(np.mean(frame * frame)))
            detection = None
            if signal_rms >= self.rms_threshold:
                detection = self._detector.detect(frame)

            note: str | None = None
            if detection is not None:
                frequency, confidence = detection
                if confidence >= self.confidence_threshold:
                    converted = frequency_to_note(frequency, max_cents=self.max_note_cents)
                    if converted is not None:
                        note = converted[0]

            self._update_note_candidate(note)

    def _update_note_candidate(self, detected_note: str | None) -> None:
        self._note_state.update(detected_note)

