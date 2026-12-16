@echo off
title Phone Cast Server
rem 60 fps. Best over USB tethering or laptop hotspot. If choppy, lower --bitrate (4000) or --width (854) first.
rem Encoder: AMD h264_amf, NVIDIA h264_nvenc, Intel h264_qsv, none libx264
PhoneCastServer.exe --encoder h264_amf --fps 60 --width 960 --bitrate 5000
pause
