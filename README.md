# 🎹 DMelody

**Real-Time Melodica to Keyboard Input Converter**

DMelody is a Windows-based Python application that detects notes played on a melodica through a microphone and converts them into corresponding computer keyboard inputs in real time.

It allows you to play a melodica and control keyboard-based applications using musical notes.

## ✨ Features

- 🎤 Real-time microphone audio capture.
- 🎵 Automatic musical note detection.
- 🎹 Frequency-based pitch recognition using a YIN-style algorithm.
- ⌨️ Converts detected notes into keyboard inputs.
- 🎛️ Customizable note-to-key mapping.
- 💾 Automatically saves learned note mappings.
- ⚡ Low-latency audio processing.
- 🔄 Automatically releases keyboard keys when notes stop.
- 🎚️ Supports selecting a specific audio input device.
- 🧪 Includes unit tests for pitch detection and note state handling.

## 🖥️ Requirements

Before installing DMelody, make sure you have:

| Requirement | Version |
|---|---|
| Operating System | Windows 10 / 11 (64-bit) |
| Python | 3.11 (64-bit) |
| Git | Recommended |
| Microphone | Required |
| Melodica | Required |

**Note:** The keyboard input engine uses the Windows API (`SendInput`), so the application is currently Windows-only.

## 📦 Dependencies

DMelody uses the following Python packages:

| Package | Minimum Version | Purpose |
|---|---|---|
| NumPy | 1.26 | Numerical processing and audio analysis |
| SoundDevice | 0.5.2 | Microphone input and audio streaming |

All required dependencies are listed in `requirements.txt`.

## 🚀 Installation

### 1. Clone the repository

```bash
git clone https://github.com/YOUR_USERNAME/DMelody.git
```

Navigate to the project directory:

```bash
cd DMelody
```

### 2. Create a virtual environment

It is recommended to use a virtual environment to keep DMelody's dependencies isolated from other Python projects.

Create a virtual environment using Python 3.11:

```powershell
py -3.11 -m venv .venv
```

### 3. Activate the virtual environment

Open PowerShell inside the project directory:

```powershell
.\.venv\Scripts\Activate.ps1
```

If PowerShell blocks script execution, you can use Command Prompt instead:

```cmd
.venv\Scripts\activate.bat
```

Once activated, your terminal should display `(.venv)`.

### 4. Upgrade pip

```bash
python -m pip install --upgrade pip
```

### 5. Install dependencies

```bash
python -m pip install -r requirements.txt
```

This installs NumPy and SoundDevice along with their required dependencies.

### 6. Verify installation

```bash
python -m pip list
```

You should see NumPy and SoundDevice in the installed packages.

## ⚡ Quick Installation (Windows)

DMelody also includes an installation script.

If Python 3.11 (64-bit) is installed and available through the Python Launcher:

1. Open the project directory.
2. Double-click `install.bat`.
3. Wait for the installation to finish.

The script automatically:

- Creates a `.venv` virtual environment.
- Upgrades pip.
- Installs dependencies from `requirements.txt`.

You do not need to manually activate the environment when using the included `.bat` launchers.

## 🎮 Usage

DMelody provides three main commands.

### 1. List Audio Devices

Before starting, check which microphone or audio input device you want to use.

```bash
python main.py devices
```

This displays available audio input devices, their host APIs, and default sample rates.

### 2. Train Note-to-Key Mappings

Before using live mode, you need to teach DMelody which keyboard key corresponds to each musical note.

Start training:

```bash
python main.py train
```

How it works:

1. Play a single note on your melodica and hold it.
2. DMelody detects the note.
3. The application asks you which keyboard key to assign.
4. Press your desired keyboard key.
5. The mapping is automatically saved.
6. Release the current note before playing the next one.

Press `ESC` to exit training.

Mappings are saved in:

```text
data/mappings.json
```

Your saved mappings remain available between sessions.

### 3. Start Live Mode

Once you have trained your note mappings, start live mode:

```bash
python main.py live
```

Bring the target application into focus.

DMelody will:

- Detect notes through your microphone.
- Find the corresponding keyboard mapping.
- Press the mapped key while the note is detected.
- Release the previous key when a different note is detected.
- Release the key when the sound stops.

Press `CTRL + C` to stop live mode.

The application automatically releases any held keyboard key when shutting down.

## 🎧 Selecting a Microphone

To select a specific audio input device, first list available devices:

```bash
python main.py devices
```

Find the device number you want to use.

For example, if your microphone has device ID `2`:

**Training:**

```bash
python main.py train --device 2
```

**Live mode:**

```bash
python main.py live --device 2
```

If no device is specified, DMelody uses the default audio input device.

## ⚙️ Configuration

DMelody uses `config.json` to control audio processing and note detection.

| Setting | Default | Description |
|---|---:|---|
| `sample_rate` | 0 | Uses the microphone's default sample rate when set to 0 |
| `hop_size` | 256 | Number of samples processed per audio step |
| `frame_size` | 2048 | Audio analysis window size |
| `min_frequency` | 180.0 | Minimum detectable frequency (Hz) |
| `max_frequency` | 1500.0 | Maximum detectable frequency (Hz) |
| `rms_threshold` | 0.004 | Minimum audio level threshold |
| `yin_threshold` | 0.18 | YIN detection threshold |
| `confidence_threshold` | 0.82 | Minimum confidence required to accept a note |
| `attack_frames` | 2 | Consecutive detection frames required to activate a note |
| `release_ms` | 100.0 | Delay before releasing a note after detection stops |
| `max_note_cents` | 60.0 | Maximum allowed deviation from the nearest musical note |
| `latency` | low | Audio stream latency preference |

You can adjust these settings in `config.json` to experiment with different microphones and acoustic environments.

## ⌨️ Supported Keyboard Keys

The keyboard engine supports:

- Letters: `A-Z`
- Numbers: `0-9`
- Function keys: `F1-F12`
- Navigation keys: `UP`, `DOWN`, `LEFT`, `RIGHT`
- `SPACE`
- `ENTER`
- `TAB`
- `BACKSPACE`
- `ESC`
- `HOME`
- `END`
- `PAGEUP`
- `PAGEDOWN`
- `INSERT`
- `DELETE`

DMelody holds only one mapped keyboard key at a time.

## 🧪 Running Tests

DMelody includes unit tests for pitch detection and note state management.

Run all tests using:

```bash
python -m unittest discover -s tests -v
```

The tests cover:

- Musical frequency-to-note conversion.
- Pitch detection at common musical frequencies.
- Silence detection.
- Note activation and release timing.
- Handling short detection interruptions.
- Switching between detected notes.

## 📁 Project Structure

```text
DMelody/
│
├── main.py
├── config.json
├── requirements.txt
│
├── install.bat
├── devices.bat
├── train.bat
├── live.bat
│
├── melodika_bridge/
│   ├── __init__.py
│   ├── audio.py
│   ├── keyboard_win.py
│   ├── notes.py
│   ├── note_state.py
│   ├── pitch.py
│   └── storage.py
│
├── data/
│   └── mappings.json
│
├── tests/
│   ├── test_pitch.py
│   └── test_note_state.py
│
├── .venv/
├── README.md
└── LICENSE
```

`.venv/` is created locally during installation and should not be committed to GitHub.

## 🐍 Managing the Virtual Environment

**Activate:**

```powershell
.\.venv\Scripts\Activate.ps1
```

**Install a new package:**

```bash
python -m pip install package-name
```

**Update requirements.txt:**

```bash
python -m pip freeze > requirements.txt
```

**List installed packages:**

```bash
python -m pip list
```

**Deactivate:**

```bash
deactivate
```

**Reinstall dependencies:**

```bash
python -m pip install -r requirements.txt
```

## ⚠️ Limitations

- DMelody currently supports Windows 10/11 (64-bit).
- The current pitch detection system is designed for monophonic input (one note at a time).
- Playing multiple notes simultaneously is not supported as independent note recognition.
- A microphone and a reasonably quiet environment are recommended for accurate detection.
- The target application must be in the foreground to receive keyboard input.
- Only the keyboard keys listed above are supported by the current keyboard engine.

## 🤝 Contributing

DMelody is an independent hobby project.

Suggestions, bug reports, and contributions are welcome.

Feel free to fork the repository, experiment with the code, and submit pull requests.

## 📜 License

This project is licensed under the MIT License. See the [LICENSE](LICENSE) file for details.

---

**DMelody — Turn your melodica into a keyboard.** 🎶
