#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""行列式面积图鉴 配乐 ——「PAPERFOLD-FSharpPhrygian」

三要素与库内旧片均不同：
  - 调性：F# 弗里几亚（F# G# A B C# D E，特征小二度 G#）/ F#3=185.00
          （旧片只有 F# 多利亚、F# 自然小调、F# 大调）
  - 音色：甘美朗铜排琴（非谐波模态 [1,2.41,3.87,5.13,6.71] + ombak 成对失谐）
          + 低频电子管呼吸 pad（三角波 + 慢速无量纲漂移）
          + 纸筒轻击（短噪声高通 + 木质共振）
  - 结构：规则折纸序列 S_{k+1}=S_k+[1]+reverse(complement(S_k))
          生成事件间隔/音级，149/8 分组重音，全程演进不循环

用法：python add_bgm.py [silent.mp4] [final.mp4]
"""
import hashlib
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
BGM = HERE / "bgm.wav"

SR = 44100
ROOT = 185.00                            # F#3
SCALE = [0, 1, 3, 5, 7, 8, 10]           # F# Phrygian
SEED = 1511
BEAT = 0.25
GROUP = 149.0 / 8.0 * BEAT               # 149/8 分组重音


def paperfolding(n):
    """折纸序列 1,1,0,1,1,0,0,1,... : S_{k+1}=S_k+[1]+reverse(complement(S_k))"""
    s = [1]
    while len(s) < n:
        s = s + [1] + [1 - v for v in reversed(s)]
    return np.array(s[:n], dtype=float)


PF = paperfolding(2048)


def pitch(deg):
    semi = SCALE[deg % len(SCALE)] + 12 * (deg // len(SCALE))
    return ROOT * 2 ** (semi / 12.0)


def events_of(duration):
    pos, idx, out = 0.18, 0, []
    while pos < duration - 0.9:
        bit = PF[idx % len(PF)]
        gap = 0.115 + 0.047 * bit + 0.021 * ((idx * 7) % 5)
        deg = (int(PF[(idx * 13 + 5) % len(PF)]) * 3 + idx // 3) % 7
        accent = abs(pos / GROUP - round(pos / GROUP)) < 0.058
        out.append((pos, deg, accent, bit))
        pos += gap
        idx += 1
    return out


def one_pole_lp(x, cutoff, dt=1.0 / SR):
    a = 1.0 - np.exp(-2.0 * np.pi * np.asarray(cutoff, dtype=float) * dt)
    y = np.zeros_like(x)
    acc = 0.0
    if a.ndim == 0:
        av = float(a)
        for i in range(len(x)):
            acc += av * (x[i] - acc)
            y[i] = acc
    else:
        for i in range(len(x)):
            acc += float(a[i]) * (x[i] - acc)
            y[i] = acc
    return y


def saron_note(audio, start, f0, dur, amp, rng):
    """甘美朗铜排琴：非谐波模态 + ombak 成对微失谐 + 敲击瞬态。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    env = (1.0 - np.exp(-loc / 0.006)) * np.exp(-3.6 * loc / dur)
    tone = np.zeros_like(loc)
    for ratio, decay in ((1.0, 3.6), (1.68, 5.2), (2.91, 6.4), (4.27, 8.1), (7.13, 10.0)):
        for cents in (-3.0, 3.0):
            fr = f0 * ratio * 2 ** (cents / 1200.0)
            tone += 0.5 * np.sin(2 * np.pi * fr * loc + 0.2 * ratio) * np.exp(-decay * loc / dur)
    strike = one_pole_lp(rng.normal(size=len(loc)), 4200.0) * np.exp(-loc * 55.0)
    audio[s0:s1] += amp * env * (0.72 * tone + 0.06 * strike)


def tube_pad(audio, start, f0, dur, amp):
    """低频电子管呼吸 pad：三角波基音 + 无理数慢速漂移 + 缓慢呼吸。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    env = (1.0 - np.exp(-loc / 1.1)) * np.exp(-0.32 * loc / dur)
    vib = 1.0 + 0.0017 * np.sin(2 * np.pi * 0.13 * loc)
    ph = 2 * np.pi * np.cumsum(f0 * vib) / SR
    tri = 2.0 / np.pi * np.arcsin(np.sin(ph))
    breath = 0.78 + 0.22 * np.sin(2 * np.pi * 0.047 * loc + 0.6) ** 2
    shimmer = 0.06 * np.sin(2 * np.pi * f0 * 1.41421356 * loc)
    audio[s0:s1] += amp * env * breath * (tri + shimmer)


def paper_tick(audio, start, amp, rng):
    """纸筒轻击：短噪声高通 + 620Hz 纸筒共振。"""
    dur = 0.16
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    raw = rng.normal(size=len(loc))
    hp = raw - one_pole_lp(raw, 900.0)
    env = np.exp(-loc * 34.0)
    body = np.sin(2 * np.pi * 620.0 * loc) * np.exp(-loc * 22.0)
    audio[s0:s1] += amp * (0.055 * hp + 0.020 * body) * env


def make_bgm(duration, path):
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(SEED)
    ev = events_of(duration)

    # 不循环底床：两个不可公度缓慢漂移，无和弦表
    t = np.arange(n) / SR
    audio += 0.0038 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.013 * t + 0.4) ** 2) \
        * np.sin(2 * np.pi * ROOT / 2 * (1 + 0.0004 * np.sin(2 * np.pi * 0.009 * t)) * t)

    # 电子管 pad：按折纸序列不规则进入，音级持续漂移
    t_pos, k = 0.12, 0
    while t_pos < duration - 4.0:
        deg = (int(PF[(k * 17 + 3) % len(PF)]) + k // 4) % 7
        tube_pad(audio, t_pos, pitch(deg),
                 4.0 + 1.6 * PF[(k * 5) % len(PF)], 0.052)
        t_pos += GROUP * (1.0 + 0.30 * PF[(k * 11 + 2) % len(PF)])
        k += 1

    # 甘美朗铜排琴：每个折纸事件一音，分组处加重并升高八度
    for i, (pos, deg, accent, bit) in enumerate(ev):
        shift = int(PF[(i * 29 + 7) % len(PF)])
        f0 = pitch(deg + shift) * (2.0 if accent and i % 9 == 0 else 1.0)
        saron_note(audio, pos, f0,
                   0.55 + 0.35 * bit, 0.112 if accent else 0.074, rng)

    # 纸筒轻击：分组重音 + 稀疏折纸 subdivision
    t_pos = 0.08
    j = 0
    while t_pos < duration - 0.3:
        paper_tick(audio, t_pos, 0.9 if j % 2 == 0 else 0.6, rng)
        t_pos += GROUP * 1.25
        j += 1
    for i, (pos, deg, accent, bit) in enumerate(ev):
        if bit == 0 and i % 5 == 0:
            paper_tick(audio, pos + 0.02, 0.45, rng)

    fade = np.ones(n)
    fi, fo = int(0.4 * SR), int(1.4 * SR)
    fade[:fi] = np.linspace(0.0, 1.0, fi)
    fade[-fo:] = np.linspace(1.0, 0.0, fo)
    audio = np.tanh(1.35 * audio * fade) / 1.35
    peak = np.max(np.abs(audio)) + 1e-12
    audio = 0.82 * audio / peak
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((audio * 32767).astype(np.int16).tobytes())
    print(f"配乐生成: {path}  ({duration:.2f}s, paperfolding, F# Phrygian)")
    print(f"  PF(1..16) = {[int(v) for v in PF[:16]]}")


def discover_old_bgms():
    """覆盖 bgm*.wav / pde_bgm / plasma_bgm / chaos_bgm；按内容 SHA256 排除自身副本。"""
    self_sha = hashlib.sha256(BGM.read_bytes()).hexdigest() if BGM.exists() else ""
    found = set()
    for pat in ("*/bgm*.wav", "*/*/bgm*.wav", "*/*/*bgm*.wav", "*/*/*/*bgm*.wav"):
        found.update(_ROOT.glob(pat))
    found.update(_OLD.glob("manim_*/*.wav"))
    kept = set()
    for p in found:
        if p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() != self_sha:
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "determinant_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "determinant_area_final.mp4"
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
