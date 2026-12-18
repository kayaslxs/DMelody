from __future__ import annotations

import argparse
import queue
import sys
import time
from pathlib import Path

from melodika_bridge.audio import AudioEngine
from melodika_bridge.keyboard_win import KeyboardInjector, read_training_key
from melodika_bridge.notes import frequency_to_note
from melodika_bridge.storage import load_config, load_mappings, save_mappings

ROOT = Path(__file__).resolve().parent
CONFIG_PATH = ROOT / "config.json"
MAPPINGS_PATH = ROOT / "data" / "mappings.json"


def list_devices() -> int:
    try:
        import sounddevice as sd
    except ImportError:
        print("sounddevice kurulu değil. Önce install.bat dosyasını çalıştırın.")
        return 1

    print("\nSes aygıtları:\n")
    devices = sd.query_devices()
    hostapis = sd.query_hostapis()
    for index, device in enumerate(devices):
        if device["max_input_channels"] > 0:
            hostapi = hostapis[device["hostapi"]]["name"]
            default_mark = " *" if index == sd.default.device[0] else ""
            print(
                f"[{index}] {device['name']} | {hostapi} | "
                f"{device['default_samplerate']:.0f} Hz{default_mark}"
            )
    print("\n* Varsayılan giriş aygıtı")
    return 0


def run_training(device: int | None) -> int:
    config = load_config(CONFIG_PATH)
    mappings = load_mappings(MAPPINGS_PATH)

    print("\n=== MELODIKA NOTA EĞİTİMİ ===")
    print("Bir nota çalın. Nota algılandığında atamak istediğiniz klavye tuşuna basın.")
    print("Eğitimden çıkmak için nota algılama beklenirken Ctrl+C veya tuş seçiminde ESC kullanın.")
    if mappings:
        print(f"Kayıtlı eşleştirme sayısı: {len(mappings)}")
    print("\nMikrofon başlatılıyor...\n")

    engine = AudioEngine(config=config, device=device)
    last_prompted_note: str | None = None

    try:
        engine.start()
        print(f"Mikrofon hazır. Örnekleme: {engine.sample_rate} Hz")
        while True:
            note = engine.current_note
            if note is None:
                last_prompted_note = None
                time.sleep(0.004)
                continue

            if note == last_prompted_note:
                time.sleep(0.004)
                continue

            last_prompted_note = note
            previous = mappings.get(note)
            if previous:
                print(f"\nAlgılanan nota: {note} (mevcut tuş: {previous})")
            else:
                print(f"\nAlgılanan nota: {note}")

            print("Atamak istediğiniz tuşa basın (ESC = çıkış): ", end="", flush=True)
            key_name = read_training_key()
            if key_name is None:
                print("\nEğitim durduruldu.")
                break

            mappings[note] = key_name
            save_mappings(MAPPINGS_PATH, mappings)
            print(f"{note} -> {key_name} kaydedildi.")
            print("Sonraki notaya geçmek için melodikadan mevcut notayı bırakın.")

            # Aynı ses sürerken aynı notanın tekrar tekrar atanmasını önle.
            while engine.current_note is not None:
                time.sleep(0.005)
            last_prompted_note = None

    except KeyboardInterrupt:
        print("\nEğitim durduruldu.")
    except Exception as exc:
        print(f"\nEğitim hatası: {exc}", file=sys.stderr)
        return 1
    finally:
        engine.stop()

    print(f"\nEşleştirmeler: {MAPPINGS_PATH}")
    return 0


def run_live(device: int | None) -> int:
    config = load_config(CONFIG_PATH)
    mappings = load_mappings(MAPPINGS_PATH)
    if not mappings:
        print("Henüz nota eşleştirmesi yok. Önce şu komutu çalıştırın: python main.py train")
        return 1

    try:
        injector = KeyboardInjector()
    except OSError as exc:
        print(f"Klavye motoru başlatılamadı: {exc}", file=sys.stderr)
        return 1

    display_events: queue.Queue[tuple[str | None, str | None]] = queue.Queue(maxsize=32)

    def on_note_change(note: str | None) -> None:
        key_name = mappings.get(note) if note is not None else None
        try:
            if key_name is None:
                injector.release()
            else:
                injector.set_key(key_name)
        except Exception as exc:
            try:
                injector.release()
            finally:
                print(f"\nKlavye girdisi hatası: {exc}", file=sys.stderr)
        try:
            display_events.put_nowait((note, key_name))
        except queue.Full:
            try:
                display_events.get_nowait()
            except queue.Empty:
                pass
            try:
                display_events.put_nowait((note, key_name))
            except queue.Full:
                pass

    engine = AudioEngine(config=config, device=device, on_note_change=on_note_change)

    print("\n=== MELODIKA CANLI KULLANIM ===")
    print("Mikrofon dinleniyor. Hedef uygulamayı öne alın; notalar eşleşen tuşu basılı tutar.")
    print("Nota değişince önceki tuş bırakılır. Sessizlikte ve çıkışta tuş bırakılır.")
    print("Çıkış: Ctrl+C\n")

    try:
        engine.start()
        print(f"Mikrofon hazır: {engine.sample_rate} Hz | {len(mappings)} eşleştirme yüklendi")
        while True:
            try:
                note, key_name = display_events.get(timeout=0.5)
            except queue.Empty:
                continue

            if note is None:
                print("\r[SESSİZ]                         ", end="", flush=True)
            elif key_name is None:
                print(f"\r{note:<5} -> EŞLEŞTİRİLMEMİŞ       ", end="", flush=True)
            else:
                print(f"\r{note:<5} -> {key_name:<12} (basılı) ", end="", flush=True)

    except KeyboardInterrupt:
        print("\nKullanım durduruluyor...")
    except Exception as exc:
        print(f"\nCanlı kullanım hatası: {exc}", file=sys.stderr)
        return 1
    finally:
        engine.stop()
        injector.release()
        injector.close()

    print("Klavye tuşları serbest bırakıldı.")
    return 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Melodika notalarını algılar ve eşleştirilmiş klavye tuşlarını basılı tutar."
    )
    subparsers = parser.add_subparsers(dest="command", required=True)

    train_parser = subparsers.add_parser("train", help="Nota-klavye eşleştirmesi eğit")
    train_parser.add_argument("--device", type=int, default=None, help="Ses giriş aygıtı numarası")

    live_parser = subparsers.add_parser("live", help="Canlı nota -> klavye modunu başlat")
    live_parser.add_argument("--device", type=int, default=None, help="Ses giriş aygıtı numarası")

    subparsers.add_parser("devices", help="Ses giriş aygıtlarını listele")
    return parser


def main() -> int:
    args = build_parser().parse_args()
    if args.command == "devices":
        return list_devices()
    if args.command == "train":
        return run_training(args.device)
    if args.command == "live":
        return run_live(args.device)
    return 2


if __name__ == "__main__":
    raise SystemExit(main())
