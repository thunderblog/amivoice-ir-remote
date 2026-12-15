"""声リモコン（PC 側）.

Enter を押す → 数秒録音 → AmiVoice API で文字に → 言葉からコマンドを決める
→ Wi-Fi で Pico 2W へ送る → Pico が赤外線を出す。

準備:
    .env に AMIVOICE_API_KEY と PICO_HOST（Pico の IP アドレス）を書く
    pip install requests sounddevice numpy python-dotenv

使い方:
    python voice_remote.py               # Enter で録音、q で終わる
    python voice_remote.py --dry-run     # Pico に送らず、判定結果だけ見る
"""

from __future__ import annotations

import argparse
import logging
import os
import sys
from pathlib import Path

import requests
from dotenv import load_dotenv

from amivoice_try import AmiVoiceError, recognize, record_wav
from intent import to_command

logger = logging.getLogger(__name__)

PICO_TIMEOUT_S = 5.0


def send_to_pico(host: str, cmd: str) -> dict:
    """Pico の /send?cmd=... を呼んで、返ってきた JSON を返す."""
    resp = requests.get(f"http://{host}/send", params={"cmd": cmd}, timeout=PICO_TIMEOUT_S)
    resp.raise_for_status()
    return resp.json()


def run_once(api_key: str, host: str | None, args: argparse.Namespace) -> None:
    wav = record_wav(args.out, args.seconds, args.device)
    try:
        result = recognize(wav, api_key, nolog=args.nolog)
    except AmiVoiceError as e:
        print(f"🤔 聞き取れませんでした（{e}）")
        return

    cmd = to_command(result.text)
    print(f"📝 「{result.text}」（信頼度 {result.confidence}・{result.elapsed_sec:.2f} 秒）")
    if cmd is None:
        print("🤷 当てはまるコマンドがありません")
        return
    print(f"➡️  コマンド: {cmd}")

    if args.dry_run or host is None:
        return
    try:
        reply = send_to_pico(host, cmd)
    except requests.RequestException as e:
        print(f"📡 Pico に届きませんでした: {e}")
        return
    print(f"📺 送信しました: {reply.get('name', cmd)}")


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="声リモコン（AmiVoice × Pico 2W）")
    p.add_argument("--seconds", type=float, default=3.0, help="録音秒数（既定 3 秒）")
    p.add_argument("--device", type=int, default=None, help="マイクのデバイス番号")
    p.add_argument("--out", type=Path, default=Path("recorded.wav"), help="録音の保存先")
    p.add_argument("--nolog", action="store_true", help="ログ保存なしのエンドポイントを使う")
    p.add_argument("--dry-run", action="store_true", help="Pico に送らない")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(message)s")
    load_dotenv()

    api_key = os.environ.get("AMIVOICE_API_KEY")
    if not api_key:
        logger.error(".env に AMIVOICE_API_KEY を書いてください")
        return 2
    host = os.environ.get("PICO_HOST")
    if not host and not args.dry_run:
        logger.error(".env に PICO_HOST（Pico の IP アドレス）を書くか、--dry-run を付けてください")
        return 2

    print("Enter で録音（q + Enter で終わる）")
    while True:
        if input("> ").strip().lower() == "q":
            return 0
        try:
            run_once(api_key, host, args)
        except requests.RequestException as e:
            print(f"🌐 AmiVoice に届きませんでした: {e}")


if __name__ == "__main__":
    sys.exit(main())
