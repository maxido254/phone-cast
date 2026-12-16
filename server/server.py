#!/usr/bin/env python3
"""Low-latency wireless screen cast server (laptop side).

Captures the screen with FFmpeg, encodes H.264 with zero-latency settings and
streams it over UDP to the phone. The phone also sends touch events back,
which are injected as mouse input (optional, needs pyautogui).
"""
import argparse, os, platform, re, socket, struct, subprocess, sys, threading, time

PORT = 5000
PAYLOAD = 1200  # bytes per UDP packet (safe under Wi-Fi MTU)


def local_ip():
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    try:
        s.connect(("8.8.8.8", 80))
        return s.getsockname()[0]
    except OSError:
        return "127.0.0.1"
    finally:
        s.close()


def ffmpeg_exe():
    """Use ffmpeg placed next to the exe/script if present, else the one on PATH."""
    base = os.path.dirname(sys.executable) if getattr(sys, "frozen", False) \
        else os.path.dirname(os.path.abspath(__file__))
    for name in ("ffmpeg.exe", "ffmpeg"):
        path = os.path.join(base, name)
        if os.path.isfile(path):
            return path
    return "ffmpeg"


def build_cmd(a, capture):
    osname = platform.system()
    vf_pre = ""
    if osname == "Windows" and capture == "ddagrab":
        # GPU desktop duplication: lower CPU use, works with most games
        inp = ["-f", "lavfi", "-i", f"ddagrab=output_idx={a.monitor}:framerate={a.fps}:draw_mouse=1"]
        vf_pre = "hwdownload,format=bgra,"
    elif osname == "Windows":
        inp = ["-f", "gdigrab", "-framerate", str(a.fps), "-draw_mouse", "1", "-i", "desktop"]
    elif osname == "Darwin":
        inp = ["-f", "avfoundation", "-framerate", str(a.fps), "-capture_cursor", "1",
               "-i", f"{a.screen}:none"]
    else:
        inp = ["-f", "x11grab", "-framerate", str(a.fps), "-i", os.environ.get("DISPLAY", ":0")]

    gop = str(max(a.fps // 2, 10))   # keyframe twice a second: fast recovery from packet loss
    br = f"{a.bitrate}k"
    buf = f"{max(a.bitrate // a.fps * 2, 50)}k"  # ~2 frames of buffer = low latency
    if a.encoder == "h264_nvenc":
        enc = ["-c:v", "h264_nvenc", "-preset", "p1", "-tune", "ll", "-rc", "cbr",
               "-zerolatency", "1", "-bf", "0", "-g", gop]
    elif a.encoder == "h264_qsv":
        enc = ["-c:v", "h264_qsv", "-preset", "veryfast", "-look_ahead", "0", "-bf", "0", "-g", gop]
    elif a.encoder == "h264_amf":
        enc = ["-c:v", "h264_amf", "-usage", "ultralowlatency", "-bf", "0", "-g", gop]
    elif a.encoder == "h264_videotoolbox":
        enc = ["-c:v", "h264_videotoolbox", "-realtime", "1", "-bf", "0", "-g", gop]
    else:
        enc = ["-c:v", "libx264", "-preset", "ultrafast", "-tune", "zerolatency",
               "-profile:v", "baseline", "-g", gop]

    return ([ffmpeg_exe(), "-loglevel", "error", "-fflags", "nobuffer", "-flags", "low_delay"] + inp +
            ["-vf", f"{vf_pre}scale={a.width}:-2,format=yuv420p"] + enc +
            ["-b:v", br, "-maxrate", br, "-bufsize", buf,
             "-bsf:v", "dump_extra=freq=keyframe", "-f", "h264", "pipe:1"])


class Streamer(threading.Thread):
    def __init__(self, sock, addr, args):
        super().__init__(daemon=True)
        self.sock, self.addr, self.args = sock, addr, args
        self.stop_evt = threading.Event()
        self.proc = None

    def send_nal(self, nal, nal_id):
        # normalise to a 4-byte start code, strip trailing zero padding
        data = b"\x00\x00\x00\x01" + nal[3:].rstrip(b"\x00")
        count = (len(data) + PAYLOAD - 1) // PAYLOAD
        for i in range(count):
            chunk = data[i * PAYLOAD:(i + 1) * PAYLOAD]
            try:
                self.sock.sendto(struct.pack(">iHH", nal_id, i, count) + chunk, self.addr)
            except OSError:
                return

    def run(self):
        captures = [self.args.capture] + (["gdigrab"] if self.args.capture != "gdigrab" else [])
        for cap in captures:
            if self.stop_evt.is_set() or self.run_once(cap):
                break
            print(f"Capture '{cap}' produced no video, trying the next method...")
        self.stop()

    def run_once(self, capture):
        """Returns True if video was produced (so no fallback is needed)."""
        cmd = build_cmd(self.args, capture)
        try:
            self.proc = subprocess.Popen(cmd, stdout=subprocess.PIPE, bufsize=0)
        except FileNotFoundError:
            print("ERROR: ffmpeg not found. Put ffmpeg.exe next to this program or install FFmpeg.")
            return True
        buf, nal_id, got = b"", 0, False
        pat = re.compile(b"\x00\x00\x01")
        while not self.stop_evt.is_set():
            chunk = self.proc.stdout.read(65536)
            if not chunk:
                break
            got = True
            buf += chunk
            starts = [m.start() for m in pat.finditer(buf)]
            if len(starts) < 2:
                continue
            for a, b in zip(starts, starts[1:]):
                self.send_nal(buf[a:b], nal_id)
                nal_id += 1
            buf = buf[starts[-1]:]
        return got

    def stop(self):
        self.stop_evt.set()
        if self.proc and self.proc.poll() is None:
            self.proc.kill()


def main():
    p = argparse.ArgumentParser()
    p.add_argument("--fps", type=int, default=60)
    p.add_argument("--width", type=int, default=960, help="stream width (height keeps aspect)")
    p.add_argument("--bitrate", type=int, default=5000, help="kbps")
    p.add_argument("--encoder", default="libx264",
                   choices=["libx264", "h264_nvenc", "h264_qsv", "h264_amf", "h264_videotoolbox"],
                   help="use a hardware encoder if you have one (lower latency + CPU)")
    p.add_argument("--capture", default="ddagrab", choices=["ddagrab", "gdigrab"],
                   help="Windows capture: ddagrab (GPU, best for games) or gdigrab (fallback)")
    p.add_argument("--monitor", type=int, default=0,
                   help="which monitor to show (0 = main, 1 = second...), e.g. a virtual display")
    p.add_argument("--screen", default="1", help="macOS avfoundation screen index")
    p.add_argument("--touch", action="store_true", help="(optional) let the phone control the mouse; off by default, phone is a display only")
    a = p.parse_args()

    pag = None
    if a.touch:
        try:
            import pyautogui
            pyautogui.PAUSE = 0
            pyautogui.FAILSAFE = False
            pag = pyautogui
        except ImportError:
            print("pyautogui not installed: touch control disabled (pip install pyautogui)")

    sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_SNDBUF, 1 << 20)
    sock.bind(("0.0.0.0", PORT))
    print(f"Phone Cast server ready. Enter this IP in the phone app: {local_ip()}  (UDP port {PORT})")

    client, streamer, last_seen = None, None, 0.0
    moved = False
    while True:
        sock.settimeout(1.0)
        try:
            data, addr = sock.recvfrom(2048)
        except socket.timeout:
            data = None
        now = time.time()
        if data:
            if data.startswith(b"HELLO"):
                last_seen = now
                if client != addr:
                    if streamer:
                        streamer.stop()
                    client = addr
                    print("Phone connected:", addr[0])
                    streamer = Streamer(sock, addr, a)
                    streamer.start()
            elif data.startswith(b"T,") and addr == client and pag:
                try:
                    _, x, y, st = data.decode().split(",")
                    w, h = pag.size()
                    px, py = int(float(x) * w), int(float(y) * h)
                    if st == "d":
                        moved = False
                        pag.moveTo(px, py)
                    elif st == "m":
                        moved = True
                        pag.moveTo(px, py)
                    elif st == "u" and not moved:
                        pag.click(px, py)
                except ValueError:
                    pass
        if client and now - last_seen > 5:
            print("Phone disconnected")
            if streamer:
                streamer.stop()
            client, streamer = None, None


if __name__ == "__main__":
    main()
