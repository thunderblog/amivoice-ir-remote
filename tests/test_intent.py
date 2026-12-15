import pytest

from intent import normalize, to_command


@pytest.mark.parametrize(
    ("text", "expected"),
    [
        ("テストします。テレビをつけてくれ", "tv_power"),  # 実際に AmiVoice から返ってきた文
        ("テレビ消して", "tv_power"),
        ("テレビの電源", "tv_power"),
        ("音量を上げて", "tv_vol_up"),
        ("テレビの音量を大きくして", "tv_vol_up"),  # 「テレビ」があっても音量が先
        ("音量下げて", "tv_vol_down"),
        ("音量を小さく", "tv_vol_down"),
        ("レコーダーつけて", "recorder"),
        ("今日はいい天気", None),
        ("テレビ", None),  # 何をするか言っていない
        ("", None),
    ],
)
def test_to_command(text, expected):
    assert to_command(text) == expected


def test_normalize_removes_punct_and_width():
    assert normalize("テレビ、ＯＮ！") == "テレビON"
