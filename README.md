# Phone Cast

Use your Android phone as a monitor for your Windows laptop: low-latency screen streaming over Wi-Fi or USB tethering. The phone is a display only (no touch control).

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
4. Your laptop screen appears on the phone. Control the laptop with its own keyboard, mouse or controller.

## Connection options
- **USB (lowest lag):** plug in the phone, turn on **USB tethering** (Settings -> Hotspot & tethering), run `ipconfig` on the laptop, and enter the IPv4 address of the new adapter in the app (not the one the server prints).
- **Laptop hotspot:** Windows Mobile hotspot (2.4 GHz for 2.4 GHz-only phones), with the laptop disconnected from other Wi-Fi.
- **Home Wi-Fi:** works, but 2.4 GHz-only phones (e.g. Itel A80) will lag at 60 fps.

## Options (`start.bat` or command line)
| Option | Meaning |
|---|---|
| `--encoder` | `h264_amf` (AMD), `h264_nvenc` (NVIDIA), `h264_qsv` (Intel), `libx264` (software, works everywhere) |
| `--fps` | frames per second (default 60) |
| `--width` | stream width (default 960) |
| `--bitrate` | kbps (default 5000) |
| `--capture` | `ddagrab` (GPU capture, default, best for games) or `gdigrab` (fallback) |
| `--monitor` | which monitor to show with `ddagrab`: 0 = main (default), 1 = second one, e.g. a virtual display |
| `--touch` | optional: let the phone control the mouse (off by default) |

If a hardware encoder fails to start, use another or `libx264`, and update your graphics driver.

## If it is laggy
- Best fix: **USB tethering** or the laptop's **Mobile hotspot**. Keep the phone close, turn off laptop Bluetooth, laptop plugged in on Best performance.
- If choppy, lower `--bitrate` (4000, then 3000) or `--width` (854) before lowering fps.
- The app skips ahead to the newest keyframe if it falls behind, and freezes briefly rather than showing glitches after packet loss.

## Gaming tips
- Run games in **borderless/windowed** mode if you get a black screen; cap the game to 60 fps; lower in-game graphics so the GPU has room for encoding.

## Phone as a second (extended) screen
By default Phone Cast mirrors your main screen. To use the phone as a separate extra monitor, add a virtual display to Windows (for example the open-source "Virtual Display Driver"), then run the server with `--monitor 1` (or the number of that display).

## Run from source (optional)
Install FFmpeg, then `python server/server.py`. The Android project is in `android/` (open in Android Studio).

## Limits
- No encryption: use on a trusted network.
