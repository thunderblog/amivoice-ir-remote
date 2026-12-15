"""AmiVoice API（同期 HTTP）の試しコード.

マイクで数秒録音して AmiVoice API へ送り、文字起こしの結果を表示する。
既存の WAV ファイルを送ることもできる。

準備:
    pip install requests sounddevice numpy python-dotenv
    # 同じフォルダに .env を作って API キーを書く（.gitignore に .env を入れる）
    AMIVOICE_API_KEY=your_api_key_here

使い方:
    python amivoice_try.py                    # 3秒録音して送る
    python amivoice_try.py --seconds 5        # 5秒録音
    python amivoice_try.py --file test.wav    # 既存の WAV を送る
    python amivoice_try.py --nolog            # ログ保存なしのエンドポイントを使う
    python amivoice_try.py --list-devices     # マイクの一覧を表示

参考: https://docs.amivoice.com/amivoice-api/manual/getting-started
"""

from __future__ import annotations

import argparse
import json
import logging
import os
import sys
import time
import wave
from dataclasses import dataclass
from pathlib import Path

import requests

logger = logging.getLogger(__name__)

ENDPOINT_LOG = "https://acp-api.amivoice.com/v1/recognize"
ENDPOINT_NOLOG = "https://acp-api.amivoice.com/v1/nolog/recognize"
DEFAULT_ENGINE = "-a-general"  # 汎用エンジン（公式クイックスタートと同じ）
SAMPLE_RATE = 16_000  # 音声認識は 16kHz で十分（公式ドキュメントの推奨）
CHANNELS = 1
SAMPLE_WIDTH = 2  # 16-bit PCM
API_KEY_ENV = "AMIVOICE_API_KEY"


@dataclass(frozen=True)
class RecognitionResult:
    """認識結果のうち、使う項目だけをまとめたもの."""

    text: str
    confidence: float | None
    utterance_id: str
    elapsed_sec: float


class AmiVoiceError(RuntimeError):
    """API がエラーを返したとき."""


def record_wav(path: Path, seconds: float, device: int | None = None) -> Path:
    """マイクから録音して 16kHz / 16-bit / モノラルの WAV で保存する."""
    import sounddevice as sd  # 録音しないとき（--file）は不要なので遅延 import

    frames = int(seconds * SAMPLE_RATE)
    print(f"🎙  {seconds:.1f} 秒録音します。話してください…")
    audio = sd.rec(
        frames,
        samplerate=SAMPLE_RATE,
        channels=CHANNELS,
        dtype="int16",
        device=device,
    )
    sd.wait()
    print("⏹  録音終了")

    # 録音レベルの確認（無音・別のマイクを拾っているときの切り分け用）
    import numpy as np

    samples = audio.astype(np.float64).ravel()
    peak = float(np.max(np.abs(samples))) / 32768 if samples.size else 0.0
    rms = float(np.sqrt(np.mean(samples**2))) / 32768 if samples.size else 0.0
    print(f"   音量: ピーク {peak:.3f} / RMS {rms:.4f}（1.0 が最大）")
    if peak < 0.02:
        print("⚠️  ほぼ無音です。--list-devices でマイクの番号を確かめて --device N を付けてください")

    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(CHANNELS)
        wf.setsampwidth(SAMPLE_WIDTH)
        wf.setframerate(SAMPLE_RATE)
        wf.writeframes(audio.tobytes())
    logger.debug("saved %s (%d frames)", path, frames)
    return path


def recognize(
    wav_path: Path,
    api_key: str,
    *,
    engine: str = DEFAULT_ENGINE,
    nolog: bool = False,
    timeout: float = 30.0,
) -> RecognitionResult:
    """WAV を同期 HTTP インタフェースへ送って結果を返す.

    WAV はヘッダに音声フォーマットが入っているので、フォーマット指定は省略できる。
    API キーは Authorization ヘッダで渡す（u パラメータでも可）。
    """
    url = ENDPOINT_NOLOG if nolog else ENDPOINT_LOG
    headers = {"Authorization": f"Bearer {api_key}"}

    start = time.perf_counter()
    with wav_path.open("rb") as f:
        resp = requests.post(
            url,
            headers=headers,
            data={"d": engine},
            files={"a": (wav_path.name, f, "audio/wav")},
            timeout=timeout,
        )
    elapsed = time.perf_counter() - start

    resp.raise_for_status()
    body = resp.json()
    logger.debug("response: %s", json.dumps(body, ensure_ascii=False, indent=2))

    # code が空でなければエラー（message に理由が入る）
    if body.get("code"):
        raise AmiVoiceError(f"code={body['code']} message={body.get('message')}")

    results = body.get("results") or []
    confidence = results[0].get("confidence") if results else None
    return RecognitionResult(
        text=body.get("text", ""),
        confidence=confidence,
        utterance_id=body.get("utteranceid", ""),
        elapsed_sec=elapsed,
    )


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    p = argparse.ArgumentParser(description="AmiVoice API 試しコード（同期 HTTP）")
    p.add_argument("--file", type=Path, help="送る WAV ファイル（省略時はマイク録音）")
    p.add_argument("--seconds", type=float, default=3.0, help="録音秒数（既定 3 秒）")
    p.add_argument("--device", type=int, default=None, help="マイクのデバイス番号")
    p.add_argument("--out", type=Path, default=Path("recorded.wav"), help="録音の保存先")
    p.add_argument("--engine", default=DEFAULT_ENGINE, help="d パラメータ（既定 -a-general）")
    p.add_argument("--nolog", action="store_true", help="ログ保存なしのエンドポイントを使う")
    p.add_argument("--list-devices", action="store_true", help="マイクの一覧を表示して終了")
    p.add_argument("-v", "--verbose", action="store_true", help="レスポンス全体を表示")
    return p.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.INFO,
        format="%(levelname)s %(message)s",
    )

    if args.list_devices:
        import sounddevice as sd

        print(sd.query_devices())
        return 0

    # .env があれば読む（python-dotenv が入っていなければ環境変数だけを見る）
    try:
        from dotenv import load_dotenv
    except ImportError:
        pass
    else:
        load_dotenv()

    api_key = os.environ.get(API_KEY_ENV)
    if not api_key:
        logger.error(".env か環境変数に %s を設定してください", API_KEY_ENV)
        return 2

    wav_path = args.file or record_wav(args.out, args.seconds, args.device)
    if not wav_path.exists():
        logger.error("ファイルが見つかりません: %s", wav_path)
        return 2

    try:
        result = recognize(wav_path, api_key, engine=args.engine, nolog=args.nolog)
    except requests.HTTPError as e:
        logger.error("HTTP エラー: %s / %s", e, e.response.text if e.response is not None else "")
        return 1
    except requests.RequestException as e:
        logger.error("通信エラー: %s", e)
        return 1
    except AmiVoiceError as e:
        logger.error("API エラー: %s", e)
        return 1

    print(f"📝 結果: {result.text or '（何も認識されませんでした）'}")
    if result.confidence is not None:
        print(f"   信頼度: {result.confidence:.3f}")
    print(f"   応答時間: {result.elapsed_sec:.2f} 秒")
    return 0


if __name__ == "__main__":
    sys.exit(main())
