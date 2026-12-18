from __future__ import annotations

import json
import os
from pathlib import Path

DEFAULT_CONFIG = {
    "sample_rate": 0,
    "hop_size": 256,
    "frame_size": 2048,
    "min_frequency": 180.0,
    "max_frequency": 1500.0,
    "rms_threshold": 0.004,
    "yin_threshold": 0.18,
    "confidence_threshold": 0.82,
    "attack_frames": 2,
    "release_ms": 100.0,
    "max_note_cents": 60.0,
    "latency": "low",
}


def load_config(path: Path) -> dict:
    if not path.exists():
        save_json(path, DEFAULT_CONFIG)
        return dict(DEFAULT_CONFIG)
    try:
        with path.open("r", encoding="utf-8") as file:
            loaded = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Ayar dosyası okunamadı: {path} ({exc})") from exc
    if not isinstance(loaded, dict):
        raise RuntimeError("config.json kök değeri JSON nesnesi olmalıdır.")
    config = dict(DEFAULT_CONFIG)
    config.update(loaded)
    validate_config(config)
    return config


def validate_config(config: dict) -> None:
    if int(config["hop_size"]) <= 0 or int(config["frame_size"]) < 512:
        raise ValueError("hop_size pozitif ve frame_size en az 512 olmalıdır.")
    if int(config["frame_size"]) % int(config["hop_size"]) != 0:
        raise ValueError("frame_size, hop_size değerinin tam katı olmalıdır.")
    if int(config["attack_frames"]) < 1:
        raise ValueError("attack_frames en az 1 olmalıdır.")
    if float(config["release_ms"]) < 0:
        raise ValueError("release_ms negatif olamaz.")


def load_mappings(path: Path) -> dict[str, str]:
    if not path.exists():
        return {}
    try:
        with path.open("r", encoding="utf-8") as file:
            data = json.load(file)
    except (OSError, json.JSONDecodeError) as exc:
        raise RuntimeError(f"Eşleştirme dosyası okunamadı: {path} ({exc})") from exc

    mappings = data.get("mappings", data) if isinstance(data, dict) else None
    if not isinstance(mappings, dict):
        raise RuntimeError("mappings.json içinde 'mappings' nesnesi bulunamadı.")
    result: dict[str, str] = {}
    for note, key in mappings.items():
        if isinstance(note, str) and isinstance(key, str):
            result[note.upper()] = key.upper()
    return result


def save_mappings(path: Path, mappings: dict[str, str]) -> None:
    payload = {"version": 1, "mappings": dict(sorted(mappings.items()))}
    save_json(path, payload)


def save_json(path: Path, data: dict) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    temporary = path.with_suffix(path.suffix + ".tmp")
    with temporary.open("w", encoding="utf-8", newline="\n") as file:
        json.dump(data, file, ensure_ascii=False, indent=2)
        file.write("\n")
        file.flush()
        os.fsync(file.fileno())
    temporary.replace(path)
