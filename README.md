# Phone Cast

Wireless (or USB-tethered) low-latency screen cast from a Windows laptop to an Android phone, with touch control.

## Download
Open the **Releases** page of this repo and get the latest build:
- `PhoneCast.apk` : the Android app
- `PhoneCast-Server-Windows.zip` : the Windows server (`PhoneCastServer.exe` + FFmpeg, nothing else to install)

(Builds are made automatically by GitHub Actions on every push to `main`. You can also download them from the **Actions** tab.)

## Use
1. **Phone:** install `PhoneCast.apk` (allow installs from unknown sources).
2. **Laptop:** unzip `PhoneCast-Server-Windows.zip`, double-click `start.bat`.
   - Windows may show a SmartScreen warning for an unsigned app: click *More info -> Run anyway*.
   - Allow it through Windows Firewall on **Private networks** (UDP port 5000).
   - The window prints the laptop's IP address.
3. Connect phone and laptop (see below), open Phone Cast, type the IP, tap **Connect**.
4. Tap/drag on the phone to move the mouse and click.

## Connection options
- **Wi-Fi / hotspot:** same network. For lowest lag use the laptop's Mobile hotspot. On 2.4 GHz-only phones edit `start.bat` to `--fps 30 --width 960 --bitrate 4000`, then raise one value at a time.
- **USB (lowest lag):** plug in the phone, turn on **USB tethering** (Settings -> Hotspot & tethering), run `ipconfig` on the laptop, and enter the IPv4 address of the new adapter in the app (not the one the server prints).

## Options (`start.bat` or command line)
| Option | Meaning |
|---|---|
| `--encoder` | `h264_amf` (AMD), `h264_nvenc` (NVIDIA), `h264_qsv` (Intel), `libx264` (software, works everywhere) |
| `--fps` | frames per second (default 60) |
| `--width` | stream width (default 1280) |
| `--bitrate` | kbps (default 8000) |
| `--no-input` | disable touch-to-mouse control |

If a hardware encoder fails to start, use another or `libx264`, and update your graphics driver.

## Run from source (optional)
`pip install pyautogui`, install FFmpeg, then `python server/server.py`. The Android project is in `android/` (open in Android Studio).

## Limits
- Primary screen only; tap-to-click and cursor move (no drag or scroll yet).
- No encryption: use on a trusted network.
