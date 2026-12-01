# -*- coding: utf-8 -*-
"""用桌面版图标生成安卓各密度 launcher 图标，并让系统回落到 PNG。

用法：python _tools/make_android_icons.py
说明：Capacitor 默认给的是 Android 机器人占位图 + adaptive icon（anydpi-v26）。
这里直接生成 48/72/96/144/192 的 PNG，删掉 anydpi-v26 目录让系统走 PNG，
避免自适应图标还要单独做前景层。
"""
import os
import shutil
import sys

from PIL import Image, ImageDraw

BASE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.normpath(os.path.join(BASE, ".."))
SRC = os.path.join(ROOT, "app", "assets", "icon.png")
RES = os.path.join(ROOT, "mobile", "android", "app", "src", "main", "res")

DENSITIES = {"mdpi": 48, "hdpi": 72, "xhdpi": 96, "xxhdpi": 144, "xxxhdpi": 192}


def round_mask(size):
    m = Image.new("L", (size, size), 0)
    d = ImageDraw.Draw(m)
    d.ellipse((0, 0, size - 1, size - 1), fill=255)
    return m


def main():
    if not os.path.exists(SRC):
        print("找不到源图标：" + SRC)
        return 1
    src = Image.open(SRC).convert("RGBA")

    for name, px in DENSITIES.items():
        d = os.path.join(RES, "mipmap-" + name)
        os.makedirs(d, exist_ok=True)
        big = src.resize((px, px), Image.LANCZOS)
        big.save(os.path.join(d, "ic_launcher.png"))

        r = big.copy()
        r.putalpha(round_mask(px))
        r.save(os.path.join(d, "ic_launcher_round.png"))

        fg = os.path.join(d, "ic_launcher_foreground.png")
        if os.path.exists(fg):
            os.remove(fg)
        print("  mipmap-%-8s %dpx" % (name, px))

    anydpi = os.path.join(RES, "mipmap-anydpi-v26")
    if os.path.isdir(anydpi):
        shutil.rmtree(anydpi)
        print("  删除 mipmap-anydpi-v26（改用 PNG 图标）")

    print("[done] 图标已生成")
    return 0


if __name__ == "__main__":
    sys.exit(main())
