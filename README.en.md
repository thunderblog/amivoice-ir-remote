# amivoice-ir-remote

[日本語](README.md) | English

A voice remote: say "テレビつけて" ("turn on the TV") and the TV turns on.
Your voice is recorded on a PC, converted to text with the [AmiVoice API](https://acp.amivoice.com/amivoice_api/), sent over Wi-Fi to a Raspberry Pi Pico 2 W, and the Pico controls the TV with infrared.

Infrared receiving, decoding, and sending use the code from the previous project, [pico2w-ir-remote](https://github.com/thunderblog/pico2w-ir-remote).

The full story is in this Zenn article (English version, machine-translated by Zenn):

**[Built a Voice Remote That Turns on the TV When You Say "Turn on the TV," Using the AmiVoice API and Raspberry Pi Pico 2 W](https://zenn.dev/thunder5178/articles/793208a11a9c27?locale=en)**

> Note: Voice commands are recognized in **Japanese** (AmiVoice's Japanese general-purpose engine). Comments in the code and messages printed by the scripts are also in Japanese.

```mermaid
flowchart LR
  A[Voice] -->|Microphone| B[PC<br>voice_remote.py]
  B -->|WAV| C[AmiVoice API]
  C -->|"テレビをつけて (turn on the TV)"| B
  B -->|"Wi-Fi<br>/send?cmd=tv_power"| D[Pico 2 W<br>voice_server.py]
  D -->|Infrared| E[TV]
```

## Tested environment

| Item | Version, etc. |
|---|---|
| PC | Windows 11, Python 3.12 (python.org build) |
| Microphone | FIFINE USB microphone |
| Microcontroller | Raspberry Pi Pico 2 W (MicroPython v1.26.1) |
| Infrared | Grove - Infrared Emitter v1.2 (GP20), Grove Shield for Pi Pico |
| Speech recognition | AmiVoice API synchronous HTTP interface (general-purpose engine `-a-general`) |

## Files

| Path | Description | Location |
|---|---|---|
| `amivoice_try.py` | Records, sends to AmiVoice, and prints the result (for a first try) | PC |
| `voice_remote.py` | The voice remote itself (record → recognize → command → send to Pico) | PC |
| `intent.py` | Decides the command from the recognized text | PC |
| `check_pico.py` | Only checks communication from the PC to the Pico | PC |
| `pico/voice_server.py` | Waits for requests over Wi-Fi and sends infrared | Pico |
| `pico/secrets_example.py` | Example of the Wi-Fi settings | Pico (as `secrets.py`) |
| `tests/` | Tests for `intent.py` | PC |

## Setup

### 1. AmiVoice API

1. Create an AmiVoice API account and **register a payment method** (the API cannot be used until you do)
2. Issue an API key under "接続情報" (Connection info) on your My Page
3. Copy `.env.example` to `.env` and write your API key in it

### 2. PC

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

If `pip.exe` is blocked with "An Application Control policy has blocked this file" (Windows Smart App Control), running `python.exe -m pip` as shown above still works.

### 3. Pico 2 W

1. Save `src/ir_decode.py`, `src/ir_encode.py`, and `src/ir_send.py` from [pico2w-ir-remote](https://github.com/thunderblog/pico2w-ir-remote) to the Pico
2. Copy `pico/secrets_example.py` to `secrets.py`, write your Wi-Fi SSID and password, and save it to the Pico (the Pico 2 W only connects to 2.4GHz Wi-Fi)
3. Save `pico/voice_server.py` to the Pico and run it. When it prints `待ち受け中: http://192.168.x.x/` ("listening on ..."), write that IP address to `PICO_HOST` in `.env`

The signals to send (`COMMANDS` in `voice_server.py`) are for the author's Panasonic TV and I-O DATA recorder. For other devices, replace them with the values you receive from your own remote.

## Usage

```powershell
.venv\Scripts\python.exe check_pico.py               # PC → Pico → TV (no voice)
.venv\Scripts\python.exe voice_remote.py --dry-run   # Voice → command (not sent to the Pico)
.venv\Scripts\python.exe voice_remote.py             # Everything connected
```

Press Enter, then speak for 3 seconds. Enter `q` to quit.

| Example phrase (Japanese) | Meaning | Command |
|---|---|---|
| テレビつけて／テレビ消して | Turn the TV on / off | `tv_power` |
| 音量上げて／音量を大きく | Volume up | `tv_vol_up` |
| 音量下げて／音量を小さく | Volume down | `tv_vol_down` |
| レコーダーつけて | Turn on the recorder | `recorder` |

## Troubleshooting

| Symptom | What to check |
|---|---|
| `code=o` `confidence is below the threshold` | No speech was captured. Check the volume meter shown after recording. To choose a microphone, find its number with `amivoice_try.py --list-devices` and pass `--device N` |
| Requests do not reach the Pico | Check that the IP after `待ち受け中:` in Thonny matches `PICO_HOST` in `.env`, and that the PC and Pico are on the same router |
| The Pico stops responding | Connections that send nothing (such as browser preconnects) are closed after 2 seconds. If it still hangs, restart the Pico |

## Security

- The API key goes in `.env`, and the Wi-Fi password in `secrets.py`. Both are excluded by `.gitignore`
- `voice_server.py` has no authentication. **Anyone on the same network can send signals.** Use it only inside your home network, and do not open its port to the internet on your router
- Recorded audio (`*.wav`) is excluded. If you do not want AmiVoice to keep logs of the audio you send, add `--nolog` to use the no-logging endpoint

## Tests (PC)

```powershell
.venv\Scripts\python.exe -m pip install pytest
.venv\Scripts\python.exe -m pytest
```

## License

[MIT License](LICENSE)
