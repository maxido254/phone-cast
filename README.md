# Phone Cast: wireless laptop screen cast to Android

## 1. Laptop (server)
1. Install Python 3 and FFmpeg (must be on PATH: `ffmpeg -version`).
2. `pip install -r server/requirements.txt`  (only needed for touch control)
3. Run: `python server/server.py`
   - NVIDIA: `--encoder h264_nvenc`, Intel: `--encoder h264_qsv`, AMD: `--encoder h264_amf`, Mac: `--encoder h264_videotoolbox`
   - Tune: `--fps 60 --width 1280 --bitrate 8000`
   - Allow Python through the firewall for UDP port 5000 (Windows will prompt).
4. It prints your laptop's IP.

## 2. Phone (Android app)
1. Open the `android/` folder in Android Studio (it creates the Gradle wrapper on sync).
2. Run on your phone (USB debugging) or Build > Build APK.
3. Phone and laptop on the same Wi-Fi (5 GHz / Wi-Fi 6 ideal; a laptop hotspot also works).
4. Enter the laptop IP, tap Connect. Tap/drag on the phone controls the mouse.

## Lowering lag
- Use a hardware encoder and 5 GHz Wi-Fi, keep the phone close to the router.
- Lower `--width` (960) or `--bitrate` if the picture smears.
- macOS: you need to grant Screen Recording permission to your terminal; use `ffmpeg -f avfoundation -list_devices true -i ""` to find the screen index for `--screen`.
