# amivoice-ir-remote

日本語 | [English](README.en.md)

「テレビつけて」と話すと、テレビがつく声リモコンです。
PC で録音した声を [AmiVoice API](https://acp.amivoice.com/amivoice_api/) で文字にして、Wi-Fi で Raspberry Pi Pico 2 W へ送り、赤外線でテレビを操作します。

赤外線の受信・解析・送信は、前のプロジェクト [pico2w-ir-remote](https://github.com/thunderblog/pico2w-ir-remote) のコードを使っています。

```mermaid
flowchart LR
  A[声] -->|マイク| B[PC<br>voice_remote.py]
  B -->|WAV| C[AmiVoice API]
  C -->|テレビをつけて| B
  B -->|"Wi-Fi<br>/send?cmd=tv_power"| D[Pico 2 W<br>voice_server.py]
  D -->|赤外線| E[テレビ]
```

## 動作を確認した環境

| 項目 | バージョンなど |
|---|---|
| PC | Windows 11・Python 3.12（python.org 版） |
| マイク | FIFINE の USB マイク |
| マイコン | Raspberry Pi Pico 2 W（MicroPython v1.26.1） |
| 赤外線 | Grove - Infrared Emitter v1.2（GP20）・Grove Shield for Pi Pico |
| 音声認識 | AmiVoice API 同期 HTTP インタフェース（汎用エンジン `-a-general`） |

## ファイル

| パス | 中身 | 置き場所 |
|---|---|---|
| `amivoice_try.py` | 録音して AmiVoice へ送り、結果を表示する（まず試す用） | PC |
| `voice_remote.py` | 声リモコンの本体（録音 → 認識 → コマンド → Pico へ送る） | PC |
| `intent.py` | 認識した文字からコマンドを決める | PC |
| `check_pico.py` | PC から Pico への通信だけを確かめる | PC |
| `pico/voice_server.py` | Wi-Fi で待ち受けて、赤外線を送る | Pico |
| `pico/secrets_example.py` | Wi-Fi の設定の見本 | Pico（`secrets.py` にして） |
| `tests/` | `intent.py` のテスト | PC |

## 準備

### 1. AmiVoice API

1. AmiVoice API のアカウントを作り、**支払方法を登録**します（登録しないと API を使えません）
2. マイページの［接続情報］で API キーを発行します
3. `.env.example` をコピーして `.env` を作り、API キーを書きます

### 2. PC

```powershell
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
```

`pip.exe` が「アプリケーション制御ポリシーによってこのファイルがブロックされました」で止まるときも、上のように `python.exe -m pip` で動きます。

### 3. Pico 2 W

1. [pico2w-ir-remote](https://github.com/thunderblog/pico2w-ir-remote) の `src/ir_decode.py`・`src/ir_encode.py`・`src/ir_send.py` を Pico に保存します
2. `pico/secrets_example.py` をコピーして `secrets.py` を作り、Wi-Fi の SSID とパスワードを書いて Pico に保存します（Pico 2 W は 2.4GHz の Wi-Fi にだけつながります）
3. `pico/voice_server.py` を Pico に保存して実行します。`待ち受け中: http://192.168.x.x/` と出たら、その IP アドレスを `.env` の `PICO_HOST` に書きます

送る信号（`voice_server.py` の `COMMANDS`）は、作者の家の Panasonic のテレビと I-O DATA のレコーダーのものです。ほかの機器では、自分のリモコンを受信した値に置き換えてください。

## 使い方

```powershell
.venv\Scripts\python.exe check_pico.py         # PC → Pico → テレビ（声なし）
.venv\Scripts\python.exe voice_remote.py --dry-run   # 声 → コマンド（Pico に送らない）
.venv\Scripts\python.exe voice_remote.py       # 全部つなぐ
```

Enter を押してから3秒間話します。`q` で終わります。

| 話す言葉の例 | コマンド |
|---|---|
| テレビつけて／テレビ消して | `tv_power` |
| 音量上げて／音量を大きく | `tv_vol_up` |
| 音量下げて／音量を小さく | `tv_vol_down` |
| レコーダーつけて | `recorder` |

## うまく動かないとき

| 症状 | 確かめるところ |
|---|---|
| `code=o` `confidence is below the threshold` | 発話が入っていない。録音後の音量表示を見る。マイクは `amivoice_try.py --list-devices` で番号を見て `--device N` |
| Pico に届かない | Thonny の `待ち受け中:` の IP と `.env` の `PICO_HOST` が同じか。PC と Pico が同じルーターにつながっているか |
| Pico が応答しなくなる | 何も送らない接続（ブラウザの先読みなど）は2秒で切るようにしてあります。それでも止まるときは Pico を再起動 |

## セキュリティについて

- API キーは `.env`、Wi-Fi のパスワードは `secrets.py` に書きます。どちらも `.gitignore` で除外しています
- `voice_server.py` には認証がありません。**同じネットワークにいる人は誰でも信号を送れます。** 家のネットワークの中だけで使い、ルーターでポートを外へ開けないでください
- 録音した声（`*.wav`）は除外しています。AmiVoice へ送った音声を記録に残したくないときは `--nolog` を付けると、ログ保存なしのエンドポイントを使います

## テスト（PC）

```powershell
.venv\Scripts\python.exe -m pip install pytest
.venv\Scripts\python.exe -m pytest
```

## ライセンス

[MIT License](LICENSE)
