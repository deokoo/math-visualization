#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""每日数学动画 #32：莫比乌斯带（风格 B · 实心曲面复刻）。

风格：逐格朗伯着色实心渐变曲面 + 1px 极细网格 + 暗琥珀等高线
      + 曲面持续旋转 6.3°/s + 下沉投影面 + 极简排版。
数学：r(u,v)=((R+v cos(u/2))cos u, (R+v cos(u/2))sin u, v sin(u/2))
      r(2π,v)=r(0,−v)；沿带面走一圈到背面、两圈才回原点；
      n(2π)=−n(0)（不可定向）；∂S 只有一条闭合边（u:0→4π）。

运行（在本目录）：
    python precheck.py
    manim -pql preview_scene.py MobiusStrip
    python check_frames.py
    manim -pqh --disable_caching mobius_scene.py MobiusStrip
    python add_bgm.py
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import numpy as np
import matplotlib
from manim import *

from mobius_draw import BG_RGB, DURATION, render_frame

HERE = Path(__file__).resolve().parent
_SANS = str(Path(matplotlib.get_data_path()) / "fonts" / "ttf" / "DejaVuSans.ttf")

config.pixel_width = 1080
config.pixel_height = 1350
config.frame_width = 8
config.frame_height = 10
config.background_color = "#131211"
config.frame_rate = 30

C_TEXT = (236, 232, 220)
C_CYAN = (74, 214, 200)
C_GRID = (104, 110, 114)


def _cn_text(text: str, px: int, color=C_TEXT, height=0.3) -> ImageMobject:
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGBA", (1900, 220), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((20, 16), text, font=ImageFont.truetype("C:/Windows/Fonts/msyh.ttc", px),
           fill=(*color, 255))
    bbox = img.getchannel("A").getbbox()
    img = img.crop(bbox) if bbox else img
    m = ImageMobject(np.asarray(img))
    if m.height > 0:
        m.scale(height / m.height)
    return m


def _en_text(text: str, px: int, color=C_CYAN, height=0.11) -> ImageMobject:
    from PIL import Image, ImageDraw, ImageFont
    img = Image.new("RGBA", (1900, 200), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.text((20, 20), text, font=ImageFont.truetype(_SANS, px), fill=(*color, 255))
    bbox = img.getchannel("A").getbbox()
    img = img.crop(bbox) if bbox else img
    m = ImageMobject(np.asarray(img))
    if m.height > 0:
        m.scale(height / m.height)
    return m


BASE_IMG = render_frame(0.0)


class MobiusPlane(ImageMobject):
    def __init__(self):
        super().__init__(np.asarray(BASE_IMG).copy())
        self.scale(config.frame_height / self.height)

    def redraw(self, t: float):
        self.pixel_array[:] = np.asarray(render_frame(t))


class MobiusStrip(Scene):
    def construct(self):
        cn_title = _cn_text("莫比乌斯带", 49, C_TEXT, 0.30).move_to([0, 4.68, 0])
        en_title = _en_text("M O B I U S   S T R I P", 17, C_CYAN, 0.11) \
            .move_to([0, 4.37, 0])
        watermark = _en_text("AIMaker-Lab", 17, C_GRID, 0.09).move_to([3.05, 4.68, 0])
        title = Group(cn_title, en_title, watermark)

        plane = MobiusPlane()
        self.add(plane)
        self.play(FadeIn(title), run_time=0.7)

        class Timeline(Animation):
            def __init__(self, mobject, **kw):
                super().__init__(mobject, run_time=DURATION, **kw)

            def interpolate_mobject(self, alpha):
                plane.redraw(alpha * DURATION)

        self.play(Timeline(plane), rate_func=linear)
        plane.redraw(DURATION - 1 / config.frame_rate)
        self.wait(0.08)
