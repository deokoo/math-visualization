#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""秩-零化度定理 配乐 ——「BEATTY-EMajorPulse」

三要素与库内旧片均不同：
  - 调性：E 大调（E F# G# A B C# D#），E3 = 164.81Hz（旧片仅 E 小调五声、E 弗里几亚）
  - 音色：梳状滤波窄脉冲弦 pad（脉冲波 + 延迟线 comb + 扫频低通）+
          三角波低音拨弦 + 硬木响棒（带通噪声 + 木共振）
  - 结构：√3 Beatty 序列 floor(k√3) 生成事件间隔与音级（旧片未用），
          137/8 分组重音，音高/相位持续漂移、全程不循环。
用法：python add_bgm.py [silent.mp4] [final.mp4]
"""
import hashlib
import math
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_OLD = HERE.parent
_ROOT = Path("C:/Users/admin/WorkBuddy")
_CANDIDATES = [HERE / "ffmpeg.exe", _OLD / "manim_gaussian" / "ffmpeg.exe",
               Path("C:/Users/admin/WorkBuddy/2026-11-17-10-23-42/manim_gaussian/ffmpeg.exe")]
FFMPEG = next((p for p in _CANDIDATES if p.exists()), None)
if FFMPEG is None:
    import imageio_ffmpeg
    FFMPEG = Path(imageio_ffmpeg.get_ffmpeg_exe())
BGM = HERE / "bgm.wav"

SR = 44100
ROOT = 164.81                           # E3
SCALE = [0, 2, 4, 5, 7, 9, 11]          # E major
SEED = 1401
BEAT = 0.25
GROUP = 137.0 / 8.0 * BEAT
BEATTY_N = 256
BEATTY = np.floor(np.arange(1, BEATTY_N + 1) * math.sqrt(3.0)).astype(int)


def pitch(deg):
    octv, idx = divmod(int(deg), len(SCALE))
    semi = SCALE[idx] + 12 * octv
    return ROOT * (2 ** (semi / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = min(n, max(1, int(atk * SR)))
    r = min(n - a, max(1, int(rel * SR)))
    if a > 0:
        e[:a] = np.linspace(0, 1, a)
    if r > 0:
        e[-r:] = np.linspace(1, 0, r)
    return e


def pulse_comb_pad(audio, start, f0, dur, amp, rng):
    """梳状滤波脉冲弦：窄脉冲波 + 整数延迟反馈 + 扫频低通，慢起持续演进。"""
    n = int(min(dur, 6.5) * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    duty = 0.35 + 0.04 * rng.random()
    phase = (t * f0 + rng.random()) % 1.0
    pulse = np.where(phase < duty, 1.0, -0.62)
    det = f0 * (1.0 + 0.0031 * np.sin(2 * np.pi * 0.07 * t))
    pulse += 0.38 * np.sin(2 * np.pi * det * 2.01 * t + rng.random() * 6.28)
    # 梳状延迟（延迟随音高，形成弦式谱线）
    delay = max(8, min(900, int(SR / max(60.0, f0))))
    out = np.zeros(n)
    for i in range(delay, n):
        out[i] = pulse[i] + 0.62 * out[i - delay]
    # 一阶低通扫频 900Hz -> 2600Hz -> 1100Hz
    a = np.zeros(n)
    fc = 900.0 + 1700.0 * np.sin(math.pi * t / max(0.1, dur)) ** 2
    alpha = np.clip(1.0 - np.exp(-2 * np.pi * fc / SR), 0.01, 0.9)
    a[0] = out[0] * alpha[0]
    for i in range(1, n):
        ai = float(alpha[i])
        a[i] = a[i - 1] + ai * (out[i] - a[i - 1])
    env = (1 - np.exp(-t / 0.62)) * np.exp(-t / (dur * 0.9))
    env *= 1 + 0.08 * np.sin(2 * np.pi * 3.7 * t + rng.random())
    audio[start:start + n] += a * env * _env(n, 0.05, 0.5) * amp * 0.085


def bass_pluck(audio, start, f0, dur, amp, rng):
    """低音拨弦：三角波基音 + 弱六次泛音 + 逐音符变化的快衰减。"""
    n = int(min(dur, 2.4) * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    tri = 2.0 / np.pi * np.arcsin(np.sin(2 * np.pi * f0 * t))
    body = tri + 0.18 * np.sin(2 * np.pi * f0 * 6.01 * t + rng.random() * 6.28)
    click = rng.standard_normal(n) * np.exp(-t / 0.011) * 0.28
    env = np.exp(-t / (0.42 + 0.22 * rng.random())) * _env(n, 0.002, 0.06)
    audio[start:start + n] += (body + click) * env * amp * 0.16


def wood_clave(audio, start, amp, rng):
    """硬木响棒：带通噪声 + 两个木质共振峰，极短衰减。"""
    n = int(0.13 * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    bp = np.zeros(n)
    beta = min(0.5, 1 - 2400.0 / SR)
    for i in range(1, n):
        bp[i] = beta * (bp[i - 1] + noise[i] - noise[i - 1])
    body = (np.sin(2 * np.pi * 1870 * t) + 0.42 * np.sin(2 * np.pi * 2910 * t))
    env = np.exp(-t / 0.027)
    audio[start:start + n] += (bp * 0.65 + body * 0.35) * env * amp * 0.10


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    audio = np.zeros(int(duration * SR))

    # 持续演进的脉冲弦 pad：Beatty 序列决定音级与时值，永不回到同一状态
    k = 0
    cursor = 0.0
    while cursor < duration - 0.6:
        deg = 6 + (BEATTY[k % BEATTY_N] % 9)
        f0 = pitch(deg)
        dur = 4.8 + 2.2 * (BEATTY[(k * 7) % BEATTY_N] % 13) / 13.0
        pulse_comb_pad(audio, int(cursor * SR), f0, dur, 0.9 + 0.2 * (k % 3), rng)
        cursor += dur * 0.62
        k += 1

    # 低音拨奏：√3 Beatty 间隔，137/8 分组重音
    t = 0.6
    k = 0
    while t < duration - 1.5:
        gap = 0.32 + 0.55 * (BEATTY[k % BEATTY_N] % 11) / 11.0
        accent = (k % 17 == 0)
        deg = (BEATTY[(k * 5) % BEATTY_N] % 12)
        f0 = pitch(deg)
        bass_pluck(audio, int(t * SR), f0, 0.9 + 0.7 * (BEATTY[(k * 3) % BEATTY_N] % 7) / 7.0,
                   1.0 if accent else 0.68, rng)
        if accent:
            wood_clave(audio, int(t * SR), 1.0, rng)
        t += gap
        k += 1

    # 稀疏响棒：分组边界（137/8 拍）与 Beatty 条件
    for j in range(int(duration / GROUP) + 1):
        tc = j * GROUP
        if tc < duration - 0.2 and (BEATTY[(j * 11) % BEATTY_N] % 5) in (0, 3):
            wood_clave(audio, int(tc * SR), 0.72, rng)

    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / peak * 0.84
    audio = np.tanh(audio * 1.15) * 0.9
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"配乐已生成: {path} ({duration:.1f}s)")


def discover_old_bgms():
    """覆盖 bgm.wav / pde_bgm / plasma_bgm / chaos_bgm 等非标准命名；按内容 SHA256 排除自身副本。"""
    self_sha = hashlib.sha256(BGM.read_bytes()).hexdigest() if BGM.exists() else ""
    found = set()
    for pat in ("*/bgm*.wav", "*/*/bgm*.wav", "*/*/*bgm*.wav", "*/*/*/*bgm*.wav"):
        found.update(_ROOT.glob(pat))
    found.update(_OLD.glob("manim_*/*.wav"))
    kept = set()
    for p in found:
        if not p.exists():
            continue
        if hashlib.sha256(p.read_bytes()).hexdigest() == self_sha:
            continue
        kept.add(p)
    return sorted(kept)


def _load_mono(path, seconds=8):
    with wave.open(str(path), "rb") as wf:
        nf = min(wf.getnframes(), int(SR * seconds))
        raw = wf.readframes(nf)
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0


def verify(path):
    step = 8
    x = _load_mono(path)[::step]
    print("\n[配乐差异检验]")
    worst = 0.0
    old = discover_old_bgms()
    for p in old:
        y = _load_mono(p)[::step]
        m = min(len(x), len(y))
        a, b = x[:m] - x[:m].mean(), y[:m] - y[:m].mean()
        cos = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
        worst = max(worst, abs(cos))
        print(f"  vs {p.parent.name}/{p.stem:24s}: {cos:+.4f}")
    print(f"  共检验 {len(old)} 部旧片，最大 |cos| = {worst:.4f} "
          f"→ {'通过 (<0.1)' if worst < 0.1 else '未通过'}")
    z = x - x.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[: len(z)]
    ac /= ac[0] + 1e-12
    lo, hi = int(0.4 * SR / step), len(ac) // 2
    peak = float(np.max(ac[lo:hi]))
    print(f"  自身自相关峰（跳过 <0.4s）: {peak:.3f} "
          f"→ {'无循环' if peak < 0.8 else '需检查'}")
    return worst, peak


def get_duration(video):
    out = subprocess.run([str(FFMPEG), "-hide_banner", "-i", str(video)],
                         capture_output=True, text=True, errors="ignore")
    m = re.search(r"Duration: (\d+):(\d+):(\d+\.\d+)", out.stderr)
    if not m:
        raise RuntimeError("无法读取视频时长")
    h, mi, s = m.groups()
    return int(h) * 3600 + int(mi) * 60 + float(s)


def main():
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "rn_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "rank_nullity_final.mp4"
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
