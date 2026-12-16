@echo off
title Phone Cast Server
rem Edit the options below. AMD: h264_amf, NVIDIA: h264_nvenc, Intel: h264_qsv, none: libx264
rem On 2.4 GHz Wi-Fi try: --fps 30 --width 960 --bitrate 4000
PhoneCastServer.exe --encoder h264_amf --fps 60 --width 1280 --bitrate 8000
pause
