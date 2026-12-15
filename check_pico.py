"""PC から Pico 2W へ直接送って、通信だけを確かめる（AmiVoice は使わない）.

使い方:
    python check_pico.py                 # .env の PICO_HOST へ tv_power を送る
    python check_pico.py tv_vol_up       # 送るコマンドを指定
"""

import os
import sys

import requests
from dotenv import load_dotenv

load_dotenv()
host = os.environ.get("PICO_HOST")
if not host:
    sys.exit(".env に PICO_HOST（Pico の IP アドレス）を書いてください")
cmd = sys.argv[1] if len(sys.argv) > 1 else "tv_power"

session = requests.Session()
session.trust_env = False  # Windows のプロキシ設定を使わない

resp = session.get(f"http://{host}/send", params={"cmd": cmd}, timeout=5)
print(resp.status_code, resp.text)
