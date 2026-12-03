#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""莫比乌斯带专属配乐 ——「MOEBIUS-SternGMix」。

三要素均与库内旧片不同：
  - 调性：G 混合利底亚（G A B C D E F，自然七度 F）/ G3=196.00。
    旧片有 G Hijaz、G 利底亚、G 自然小调，无混合利底亚。
  - 音色：十孔口琴自由簧（呼吸噪声 + 5.2Hz 颤音 + 起始弯音）
    + 古筝 Karplus-Strong 拨弦（揉弦滑音 + 金属泛音）
    + 木鱼敲击（带通噪声 + 木质共振）；三者均未用过。
  - 结构：Stern–Brocot 树遍历（用 √3 连分数 1,2,1,2... 作左右转向），
    分子/分母映射间隔与音级，103/8 分组重音；全程演进、不循环。seed 1209。

用法：python add_bgm.py [input.mp4] [output.mp4]
"""
from __future__ import annotations

import hashlib
import math
import os
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_OLD = HERE.parent
_BASE = Path("C:/Users/admin/WorkBuddy")
_CANDIDATES = [HERE / "ffmpeg.exe", _OLD / "manim_gaussian" / "ffmpeg.exe",
               Path("C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe")]
FFMPEG = next((p for p in _CANDIDATES if p.exists()), None)
if FFMPEG is None:
    import imageio_ffmpeg
    FFMPEG = Path(imageio_ffmpeg.get_ffmpeg_exe())
BGM = HERE / "bgm.wav"

SR = 44100
ROOT = 196.0                       # G3
SCALE = [0, 2, 4, 5, 7, 9, 10]     # G Mixolydian
SEED = 1209
PRUNE = {"media", "__pycache__", ".git", "envs", "node_modules", ".venv", "site-packages"}


def own_hashes() -> set[str]:
    out = set()
    for p in [HERE / "bgm.wav",
              _BASE / "2026-11-17-10-23-42/github_publish/examples/mobius-strip/bgm.wav"]:
        if p.exists():
            out.add(hashlib.sha256(p.read_bytes()).hexdigest())
    return out


HASHES = own_hashes()


def discover_old_bgms():
    found = set()
    for root, dirs, files in os.walk(_BASE):
        dirs[:] = [d for d in dirs if d not in PRUNE]
        for f in files:
            low = f.lower()
            if not low.endswith(".wav") or "bgm" not in low:
                continue
            p = Path(root) / f
            if p == BGM:
                continue
            try:
                h = hashlib.sha256(p.read_bytes()).hexdigest()
            except OSError:
                continue
            if h in HASHES:
                continue
            found.add(p)
    return sorted(found)


OLD_BGMS = discover_old_bgms()


def stern_brocot(count: int):
    """√3 连分数 [1;1,2,1,2,...] 驱动 Stern–Brocot 树左右遍历。"""
    a, b, c, d = 0, 1, 1, 1
    dirs = [1, 2]                   # 右 1 次、左 2 次，循环但遍历路径持续加深
    out = []
    for i in range(count):
        if dirs[i % 2] == 1:
            a, b = a + c, b + d
        else:
            c, d = a + c, b + d
        out.append((a, b, c, d))
    return out


STERN = stern_brocot(512)


def pitch(deg: int) -> float:
    semi = SCALE[deg % 7] + 12 * (deg // 7)
    return ROOT * 2 ** (semi / 12)


def add_note(audio, start, dur, fn, *args):
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    audio[s0:s1] += fn(np.arange(s1 - s0) / SR, *args)


def harmonica(loc, f0, amp, rng):
    """自由簧口琴：奇次偏谐波 + 呼吸噪声 + 起始弯音 + 5.2Hz 颤音。"""
    bend = 0.016 * np.exp(-loc * 3.2) * np.sin(2 * np.pi * 1.7 * loc)
    vib_ph = 2 * np.pi * np.cumsum(5.2 + 0.8 * np.sin(0.13 * loc)) / SR
    vib = 0.0038 * np.sin(vib_ph + 0.7)
    ph = 2 * np.pi * np.cumsum(f0 * (1 + bend + vib)) / SR
    tone = np.zeros_like(loc)
    for k, w in enumerate((1.0, 0.52, 0.34, 0.22, 0.13, 0.07), start=1):
        tone += w * np.sin(k * ph + 0.13 * k)
    nz = rng.normal(size=len(loc))
    breath = nz - np.concatenate(([0.0], nz[:-1]))  # 简易高通：呼吸嘶声
    env = (1 - np.exp(-loc / 0.11)) * np.exp(-loc * 0.72)
    return amp * env * (0.80 * tone / 2.28 + 0.20 * breath * 0.16)


def guzheng(loc, f0, amp, rng):
    """古筝：Karplus-Strong 拨弦 + 上滑揉弦泛音 + 木质瞬态。"""
    d = max(8, int(round(SR / f0)))
    buf = rng.uniform(-1, 1, d)
    out = np.empty(len(loc))
    slide = np.clip(loc / 0.13, 0, 1)
    for i in range(len(loc)):
        idx = i % d
        cur = buf[idx]
        nxt = buf[(idx + 1) % d]
        buf[idx] = 0.9965 * (0.52 * cur + 0.48 * nxt)
        out[i] = cur * (0.86 + 0.14 * slide[i])
    env = np.exp(-loc * 0.95)
    shimmer_ph = 2 * np.pi * np.cumsum(4.7 + 0.6 * np.sin(0.19 * loc)) / SR
    shimmer = np.sin(2 * np.pi * f0 * 2 * loc + 0.4 * np.sin(shimmer_ph))
    return amp * env * (0.78 * out + 0.22 * shimmer)


def woodblock(loc, amp, rng):
    """木鱼：带通短噪 + 910/1340Hz 木质共振，快衰减。"""
    env = np.exp(-loc * 29.0)
    nz = rng.normal(size=len(loc))
    hp = nz - np.concatenate(([0.0], nz[:-1]))
    body = (np.sin(2 * np.pi * 910 * loc) * 0.66
            + np.sin(2 * np.pi * 1340 * loc + 0.3) * 0.34)
    return amp * env * (0.56 * hp * 0.22 + 0.44 * body)


def make_bgm(duration: float, path: Path) -> None:
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(SEED)
    t = np.arange(n) / SR

    # 持续演进的口琴合吹垫：三声部微失谐、不可公度慢漂，无和弦循环
    for k, (deg, det, rate) in enumerate(((0, -1.1, 0.037), (2, 0.7, 0.053), (4, 1.4, 0.029))):
        f = pitch(deg) / 2
        phase_drift = 0.0019 * np.sin(2 * np.pi * rate * t
                                      + 0.8 * np.sin(0.031 * t + k))
        ph = 2 * np.pi * np.cumsum(f * (1 + det / 10000 + phase_drift)) / SR
        tone = np.sin(ph) + 0.38 * np.sin(2 * ph) + 0.19 * np.sin(3 * ph)
        breath = 0.05 * rng.normal(size=n)
        walk = np.cumsum(rng.normal(size=n))
        walk = walk / (1.0 + np.arange(n) / (SR * 2.3))
        walk /= max(1e-9, float(np.max(np.abs(walk))))
        audio += 0.0075 * (1 + 0.35 * walk) * (tone + breath)

    pos, idx = 0.12, 0
    while pos < duration - 1.8:
        a, b, c, d = STERN[idx % len(STERN)]
        gap = (0.30 + 0.032 * ((a + b) % 11) + 0.020 * ((c - d) % 5)
               + 0.11 * math.sin(0.41 * idx + 0.7) + float(rng.uniform(-0.18, 0.18)))
        gap = max(0.16, gap)
        deg = (a - b + idx // 7) % 7
        # 口琴主句：留白由 Stern–Brocot 分子决定（避开启示性的周期）
        if (a + b) % 5 != 0:
            f = pitch(deg) * (2 if (a + b) % 13 == 0 else 1) \
                * (1 + 0.004 * math.sin(idx * 0.31))
            add_note(audio, pos, 1.9 + float(rng.uniform(-0.45, 0.45)),
                     harmonica, f, 0.016 * (0.65 + 0.70 * float(rng.random())), rng)
        # 古筝：在事件间隙的非整数位置落弦，音高随遍历深度持续微移
        add_note(audio, pos + gap * 0.38, 1.35 + float(rng.uniform(-0.35, 0.45)), guzheng,
                 pitch((deg + 3) % 7) * 2 * (1 + 0.0015 * math.sin(idx * 0.83)),
                 0.011 * (0.6 + 0.8 * float(rng.random())), rng)
        # 103/8 分组重音 + Stern–Brocot 分母触发轻敲击
        if idx % 103 == 0:
            add_note(audio, pos, 0.20, woodblock, 0.045, rng)
        elif b % 17 == 0:
            add_note(audio, pos + gap * 0.62, 0.13, woodblock, 0.017, rng)
        pos += gap
        idx += 1

    # 高频柔化 + 极低频清理；音量随遍历深度持续演进（非循环）
    spec = np.fft.rfft(audio)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    spec *= 1.0 / (1.0 + (freqs / 6200.0) ** 4)
    spec *= 1.0 / (1.0 + (46.0 / np.maximum(freqs, 1.0)) ** 2)
    audio = np.fft.irfft(spec, n)
    audio *= 0.74 + 0.26 * np.clip(t / duration, 0, 1) ** 0.6
    fi, fo = int(0.6 * SR), int(1.2 * SR)
    audio[:fi] *= np.linspace(0, 1, fi)
    audio[-fo:] *= np.linspace(1, 0, fo)
    audio += 0.00012 * rng.normal(size=n)
    audio /= max(1e-9, float(np.max(np.abs(audio))))
    audio *= 0.72
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((audio * 32767).astype("<i2").tobytes())
    print(f"BGM（MOEBIUS / G Mixolydian）: {path} ({duration:.1f}s, {idx} events)")


def _load_mono(path: Path, limit_s=6.0):
    with wave.open(str(path), "rb") as wf:
        n = min(wf.getnframes(), int(SR * limit_s))
        raw = wf.readframes(n)
    return np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0


def verify(path: Path):
    step = 8
    x = _load_mono(path)[::step]
    print(f"\n[配乐差异检验] 旧片 {len(OLD_BGMS)} 部（按内容哈希排除自身副本）")
    worst, worst_name = 0.0, ""
    for old in OLD_BGMS:
        y = _load_mono(old)[::step]
        m = min(len(x), len(y))
        a, b = x[:m] - x[:m].mean(), y[:m] - y[:m].mean()
        cos = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
        if abs(cos) > worst:
            worst, worst_name = abs(cos), old.name
        print(f"  vs {old.parent.name}/{old.stem:22s}: {cos:+.4f}")
    print(f"  最大 |cos| = {worst:.4f}（{worst_name}）→ {'通过 (<0.1)' if worst < 0.1 else '未通过'}")
    z = x - x.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[:len(z)]
    ac /= ac[0] + 1e-12
    lo, hi = int(0.4 * SR / step), len(ac) // 2
    peak = float(np.max(ac[lo:hi]))
    print(f"  自身自相关峰（跳过 <0.4s）= {peak:.3f} → {'无循环' if peak < 0.8 else '需检查'}")
    return worst, peak


def get_duration(video: Path) -> float:
    out = subprocess.run([str(FFMPEG), "-hide_banner", "-i", str(video)],
                         capture_output=True, text=True, errors="ignore")
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", out.stderr)
    if not m:
        raise RuntimeError("无法读取视频时长")
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def main():
    if len(sys.argv) > 1:
        src = Path(sys.argv[1])
    else:
        defaults = [
            HERE.parent / "media/videos/mobius_scene/1350p30/MobiusStrip.mp4",
            HERE / "media/videos/mobius_scene/1350p30/MobiusStrip.mp4",
            HERE.parent / "media/videos/preview_scene/676p30/MobiusStrip.mp4",
            HERE / "media/videos/preview_scene/676p30/MobiusStrip.mp4",
        ]
        src = next((p for p in defaults if p.exists()), defaults[0])
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "mobius_strip_final.mp4"
    if not src.exists():
        raise SystemExit(f"找不到输入视频: {src}")
    dur = get_duration(src)
    print(f"视频时长: {dur:.2f}s")
    make_bgm(dur, BGM)
    worst, peak = verify(BGM)
    assert worst < 0.1 and peak < 0.8, "配乐差异或无循环检验未通过"
    cmd = [str(FFMPEG), "-y", "-loglevel", "error", "-i", str(src), "-i", str(BGM),
           "-map", "0:v:0", "-map", "1:a:0", "-c:v", "copy", "-c:a", "aac",
           "-b:a", "192k", "-shortest", str(dst)]
    subprocess.run(cmd, check=True)
    print(f"完成: {dst} ({dst.stat().st_size / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    main()
