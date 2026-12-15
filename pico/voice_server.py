"""
声リモコンの受け手 - Pico 2W（MicroPython）

PC から Wi-Fi で「どの信号を送るか」を受け取り、Grove の IR LED から赤外線を送る。
赤外線を出す部分は pico2w-ir-remote の ir_send.py をそのまま使う。

事前準備（Pico 本体に保存するもの）
  - ir_decode.py・ir_encode.py・ir_send.py（pico2w-ir-remote の src/ から）
  - secrets.py（Wi-Fi の SSID とパスワード。secrets_example.py をコピーして作る）
  - このファイル（PC なしで動かすなら main.py という名前で保存）

使い方
  実行すると IP アドレスが表示される。PC から
    http://<IPアドレス>/send?cmd=tv_power
  にアクセスすると、その信号を送る。/ にアクセスすると送れる信号の一覧が返る。
"""

import json
import socket
import time

import network
import rp2

import ir_encode
import ir_send
import secrets

PORT = 80
WIFI_TIMEOUT_S = 20

# PC から送られてくる名前 → (表示名, durations, 送る回数)
COMMANDS = {
    "tv_power": ("テレビ 電源", ir_encode.encode_aeha([0x02, 0x20, 0x80, 0x00, 0x3D, 0xBD], t=437), 1),
    "tv_vol_up": ("テレビ 音量＋", ir_encode.encode_aeha([0x02, 0x20, 0x80, 0x00, 0x20, 0xA0], t=437), 1),
    "tv_vol_down": ("テレビ 音量－", ir_encode.encode_aeha([0x02, 0x20, 0x80, 0x00, 0x21, 0xA1], t=437), 1),
    "recorder": ("I-O DATA レコーダー", ir_encode.encode_nec([0x85, 0xE3, 0x3A, 0x17]), 1),
}


def connect_wifi():
    rp2.country("JP")
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    wlan.config(pm=0xA11140)          # 省電力を切って、受信の取りこぼしを減らす
    wlan.connect(secrets.WIFI_SSID, secrets.WIFI_PASSWORD)
    start = time.time()
    while not wlan.isconnected():
        if time.time() - start > WIFI_TIMEOUT_S:
            raise RuntimeError("Wi-Fi につながりません（status={}）".format(wlan.status()))
        time.sleep(0.5)
    return wlan.ifconfig()[0]


def parse_query(path):
    """'/send?cmd=tv_power' → ('/send', {'cmd': 'tv_power'})"""
    if "?" not in path:
        return path, {}
    route, query = path.split("?", 1)
    params = {}
    for pair in query.split("&"):
        if "=" in pair:
            k, v = pair.split("=", 1)
            params[k] = v
    return route, params


def respond(conn, status, body):
    data = json.dumps(body).encode()
    conn.send("HTTP/1.0 {}\r\nContent-Type: application/json\r\nContent-Length: {}\r\n\r\n".format(
        status, len(data)).encode())
    conn.send(data)


def handle(conn, pwm):
    try:
        request = conn.recv(1024).decode()
    except OSError:                                  # タイムアウト（何も送られてこなかった）
        return
    print("受信:", request.split("\r\n", 1)[0])
    first_line = request.split("\r\n", 1)[0]          # 'GET /send?cmd=tv_power HTTP/1.1'
    parts = first_line.split(" ")
    if len(parts) < 2:
        respond(conn, "400 Bad Request", {"ok": False, "error": "bad request"})
        return
    route, params = parse_query(parts[1])

    if route == "/":
        respond(conn, "200 OK", {"ok": True, "commands": list(COMMANDS)})
    elif route == "/send":
        cmd = params.get("cmd", "")
        if cmd not in COMMANDS:
            respond(conn, "404 Not Found", {"ok": False, "error": "unknown cmd: " + cmd})
            return
        name, durations, repeat = COMMANDS[cmd]
        ir_send.send(pwm, durations, repeat=repeat)
        print("送りました:", name)
        respond(conn, "200 OK", {"ok": True, "cmd": cmd, "name": name})
    else:
        respond(conn, "404 Not Found", {"ok": False, "error": "not found"})


def main():
    ip = connect_wifi()
    pwm = ir_send.make_pwm()
    addr = socket.getaddrinfo("0.0.0.0", PORT)[0][-1]
    server = socket.socket()
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind(addr)
    server.listen(2)
    print("待ち受け中: http://{}/  （送れる信号: {}）".format(ip, ", ".join(COMMANDS)))
    try:
        while True:
            conn, client = server.accept()
            # ブラウザは先回りで接続だけ開いて何も送らないことがある。
            # 待ち続けると次のリクエストを受けられないので、2秒で見切る
            conn.settimeout(2)
            try:
                handle(conn, pwm)
            except Exception as e:      # 1回の失敗で止めない
                print("エラー:", e)
                try:
                    respond(conn, "500 Internal Server Error", {"ok": False, "error": str(e)})
                except OSError:
                    pass
            finally:
                conn.close()
    finally:
        server.close()
        pwm.duty_u16(0)
        pwm.deinit()


if __name__ == "__main__":
    main()
