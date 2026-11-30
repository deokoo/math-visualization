#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""拉格朗日乘数法成片专用配乐 ——「DRIFTGRAIN-AHarmonic」

与库内旧片在调性 / 音色 / 节奏结构三样上全部不同：
  - 调性：A 和声小调（A B C D E F G♯，A2=110Hz），含 characteristic G♯，
    与旧片的 A 小调五声、C# 自然小调、Bb 大调等均不同
  - 音色：颗粒合成云垫（Hann 窗短粒 + 微失谐）+ 泛音反馈啸叫弦
    + 金属沙锤高通噪声；此前未用过颗粒云与反馈啸叫
  - 结构：Logistic 映射 r=3.7 生成的非周期事件间隔（53/8 分组重音），
    全程演进、不循环；避开 π 位 / 斐波那契 / Lucas / 质数 / 平方数 /
    三角数 / 随机游走 / φ / 倒计数等已用生成规则

用法：python add_bgm.py [input.mp4] [output.mp4]
"""
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_OLD = HERE.parent
_CANDIDATES = [HERE / "ffmpeg.exe", _OLD / "manim_gaussian" / "ffmpeg.exe"]
FFMPEG = next((p for p in _CANDIDATES if p.exists()), None)
if FFMPEG is None:
    import imageio_ffmpeg
    FFMPEG = Path(imageio_ffmpeg.get_ffmpeg_exe())
BGM = HERE / "bgm.wav"

SR = 44100
ROOT = 110.0                        # A2
SCALE = [0, 2, 3, 5, 7, 8, 11]      # A harmonic minor: A B C D E F G#
SEED = 291129
LOGISTIC_R = 3.7

_BASE = Path("C:/Users/admin/WorkBuddy")


def discover_old_bgms():
    found = set()
    for d in _BASE.glob("*/bgm*.wav"):
        found.add(d)
    for d in _BASE.glob("*/*/bgm.wav"):
        found.add(d)
    # 覆盖非标准命名的旧片配乐（pde_bgm / plasma_bgm / chaos_bgm 及仓库副本）
    for d in _BASE.glob("*/*/*bgm*.wav"):
        found.add(d)
    for d in _OLD.glob("manim_*/bgm.wav"):
        found.add(d)
    found.discard(BGM)
    return sorted(found)


OLD_BGMS = discover_old_bgms()


def pitch(deg):
    semi = SCALE[deg % len(SCALE)] + 12 * (deg // len(SCALE))
    return ROOT * 2 ** (semi / 12)


def logistic_events(duration, rng):
    """r=3.7 的混沌序列决定事件间隔与音级；53/8 分组加重音。"""
    x = 0.317
    for _ in range(80):             # 丢弃暂态
        x = LOGISTIC_R * x * (1.0 - x)
    pos = 0.16
    events = []
    idx = 0
    while pos < duration - 1.2:
        x = LOGISTIC_R * x * (1.0 - x)
        gap = 0.24 + 0.62 * x
        deg = int(x * 1000) % 7
        octave = 1 + (idx % 3 == 0)
        events.append((pos, deg, octave, x, idx))
        pos += gap
        idx += 1
    return events


def grain(audio, start, f0, dur, amp, rng):
    """颗粒合成：Hann 窗短粒，微失谐三谐波，慢速音高漂移。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    n = s1 - s0
    loc = np.arange(n) / SR
    env = np.sin(np.pi * loc / dur) ** 2
    det = 1.0 + 0.0025 * np.sin(2 * np.pi * (0.7 + 0.3 * rng.random()) * loc)
    out = np.zeros(n)
    for k in (1, 2, 3):
        out += np.sin(2 * np.pi * f0 * k * det * loc + 0.7 * k) / (k ** 1.35)
    audio[s0:s1] += amp * env * out / 1.7


def feedback_squeal(audio, start, f0, dur, amp):
    """泛音反馈啸叫弦：缓慢上滑 + 五次泛音，非敲击式长音。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    t = loc / max(dur, 1e-6)
    env = (1.0 - np.exp(-loc / 0.28)) * np.exp(-1.6 * t)
    glide = 0.985 + 0.075 * t + 0.003 * np.sin(2 * np.pi * 2.3 * loc)
    phase = 2 * np.pi * np.cumsum(f0 * glide) / SR
    out = np.zeros_like(loc)
    for k in (1, 2, 3, 4, 5):
        out += np.sin(k * phase + 0.41 * k) / (k ** 0.92)
    audio[s0:s1] += amp * env * out / 2.4


def metal_shaker(audio, start, amp, rng):
    """金属沙锤：高通噪声 + 高频金属环，短促不刺耳。"""
    dur = 0.13
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    n = s1 - s0
    loc = np.arange(n) / SR
    noise = rng.normal(size=n)
    hp = noise[1:] - noise[:-1]
    hp = np.concatenate(([hp[0]], hp))
    env = np.exp(-loc * 28.0)
    ring = np.sin(2 * np.pi * 5870 * loc) * np.exp(-loc * 39.0)
    audio[s0:s1] += amp * (0.7 * hp * env + 0.3 * ring)


def make_bgm(duration: float, path: Path) -> None:
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(SEED)
    events = logistic_events(duration, rng)

    # 极缓慢演进的低频底床（非循环、无和弦表）
    t = np.arange(n) / SR
    drift = 0.65 + 0.35 * np.sin(2 * np.pi * 0.031 * t + 0.7) ** 2
    audio += 0.009 * drift * np.sin(2 * np.pi * ROOT / 2 * t)
    audio += 0.005 * drift * np.sin(2 * np.pi * ROOT * 1.5 * (1 + 0.0008 * np.sin(2 * np.pi * 0.017 * t)) * t)

    for pos, deg, octave, x, idx in events:
        base = pitch(deg) * (2 ** (octave - 1))
        # 每个事件播 3~6 粒，密度由混沌值决定，形成持续演进的云垫
        grains = 3 + int(x * 4)
        for g in range(grains):
            gdur = 0.055 + 0.09 * rng.random()
            goff = g * (0.031 + 0.014 * rng.random())
            f = base * (2 ** ((rng.integers(0, 3)) / 12)) * (1 + 0.0018 * rng.normal())
            grain(audio, pos + goff, f, gdur, 0.014 + 0.006 * x, rng)
        # 每 53/8 分组（第 53 个事件）一次泛音啸叫长音，音高继续漂移
        if idx % 53 == 0:
            feedback_squeal(audio, pos, pitch((deg + 2) % 7) * 2,
                            1.4 + 0.6 * x, 0.035)
        metal_shaker(audio, pos, 0.011 + 0.014 * x, rng)
        if idx % 7 == 3:
            metal_shaker(audio, pos + 0.16, 0.007, rng)

    # 高频柔化 + 低频清理
    spec = np.fft.rfft(audio)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    spec *= 1.0 / (1.0 + (freqs / 5200.0) ** 4)
    spec *= 1.0 / (1.0 + (55.0 / np.maximum(freqs, 1.0)) ** 2)
    audio = np.fft.irfft(spec, n)

    # 整体缓慢呼吸（不循环、不分页静默）
    audio *= 0.86 + 0.14 * np.sin(2 * np.pi * 0.041 * t + 1.4) ** 2
    fi, fo = int(0.8 * SR), int(1.4 * SR)
    audio[:fi] *= np.linspace(0, 1, fi)
    audio[-fo:] *= np.linspace(1, 0, fo)
    audio += 0.00016 * rng.normal(size=n)
    audio /= max(1e-9, float(np.max(np.abs(audio))))
    audio *= 0.74
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((audio * 32767).astype("<i2").tobytes())
    print(f"BGM（DRIFTGRAIN / A-Harmonic）: {path} ({duration:.1f}s, {len(events)} events)")


def _load_mono(path: Path, limit_s=6.0):
    with wave.open(str(path), "rb") as wf:
        n = min(wf.getnframes(), int(SR * limit_s))
        raw = wf.readframes(n)
    return np.frombuffer(raw, dtype="<i2").astype(np.float64) / 32768.0


def verify(path: Path):
    step = 8
    x = _load_mono(path)[::step]
    print("\n[配乐差异检验]")
    worst = 0.0
    for old in OLD_BGMS:
        y = _load_mono(old)[::step]
        m = min(len(x), len(y))
        a, b = x[:m] - x[:m].mean(), y[:m] - y[:m].mean()
        cos = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
        worst = max(worst, abs(cos))
        print(f"  vs {old.parent.name}/{old.stem:20s}: {cos:+.4f}")
    print(f"  共检验 {len(OLD_BGMS)} 部旧片，最大 |cos| = {worst:.4f} "
          f"→ {'通过 (<0.1)' if worst < 0.1 else '未通过'}")
    z = x - x.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[: len(z)]
    ac /= ac[0] + 1e-12
    lo, hi = int(0.4 * SR / step), len(ac) // 2
    peak = float(np.max(ac[lo:hi]))
    print(f"  自身自相关峰（跳过 <0.4s）: {peak:.3f}  "
          f"→ {'无循环' if peak < 0.8 else '需检查'}")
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else \
        HERE / "media/videos/lagrange_scene/1350p30/LagrangeMultiplier.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else \
        HERE.parent / "lagrange_multiplier_final.mp4"
    if not src.exists():
        raise SystemExit(f"找不到输入视频: {src}")
    dur = get_duration(src)
    print(f"视频时长: {dur:.2f}s")
    make_bgm(dur, BGM)
    worst, peak = verify(BGM)
    assert worst < 0.1 and peak < 0.8, "配乐差异或无循环检验未通过"
    cmd = [str(FFMPEG), "-y", "-loglevel", "error",
           "-i", str(src), "-i", str(BGM),
           "-map", "0:v:0", "-map", "1:a:0",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(dst)]
    subprocess.run(cmd, check=True)
    print(f"完成: {dst} ({dst.stat().st_size / 1024 / 1024:.1f} MB)")


if __name__ == "__main__":
    main()
