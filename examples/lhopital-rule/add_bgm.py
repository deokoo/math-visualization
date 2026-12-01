#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""洛必达法则成片配乐 ——「MORSEBRASS-EbDorian」

三要素与库内旧片均不同：
  - 调性：Eb 多利亚（Eb F Gb Ab Bb C Db，Eb3=155.56），旧片只有 Eb 混合利底亚
  - 音色：弓弦合成器 pad（谐波+弓噪声+慢颤音）+ 低音铜管号角（滤波扫频+钟形共振）
          + 水滴打击（快速下滑正弦）；三者均未用过
  - 结构：Thue-Morse 自相似序列（0,01,0110,01101001,...）生成事件间隔与音级，
          71/8 分组重音，全程不循环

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
ROOT = 155.56                            # Eb3
SCALE = [0, 2, 3, 5, 7, 9, 10]           # Eb Dorian
SEED = 1201
BEAT = 0.26
GROUP = 71.0 / 8.0 * BEAT                # 71/8 分组重音


def thue_morse(n_iter=6):
    seq = [0]
    for _ in range(n_iter):
        seq = seq + [1 - b for b in seq]
    return seq


TM = thue_morse(6)


def pitch(deg):
    semi = SCALE[deg % len(SCALE)] + 12 * (deg // len(SCALE))
    return ROOT * 2 ** (semi / 12.0)


def events_of(duration):
    """Thue-Morse 非周期事件流；返回 (pos, deg, accent)。"""
    pos, idx, out = 0.18, 0, []
    while pos < duration - 0.9:
        b = TM[idx % len(TM)]
        gap = 0.17 + 0.19 * b + 0.035 * ((idx * 7) % 5)
        deg = (TM[(idx * 3 + 1) % len(TM)] * 3 + TM[(idx * 5 + 2) % len(TM)] * 2
               + idx % 7) % 7
        accent = abs((pos / GROUP) - round(pos / GROUP)) < 0.055
        out.append((pos, deg, accent))
        pos += gap
        idx += 1
    return out


def one_pole_lp(x, cutoff, dt=1.0 / SR):
    a = 1.0 - np.exp(-2.0 * np.pi * cutoff * dt)
    y = np.zeros_like(x)
    acc = 0.0
    for i in range(len(x)):
        acc += a * (x[i] - acc)
        y[i] = acc
    return y


def bowed_note(audio, start, f0, dur, amp, rng):
    """弓弦 pad：奇次谐波 + 弓噪声 + 4.6Hz 颤音 + 慢起音。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    u = loc / dur
    env = (1.0 - np.exp(-loc / 0.38)) * np.exp(-1.35 * u)
    vib = 0.0042 * np.sin(2 * np.pi * 4.6 * loc + 0.4)
    phase = 2 * np.pi * np.cumsum(f0 * (1.0 + vib)) / SR
    tone = np.zeros_like(loc)
    for k in range(1, 10):
        tone += np.sin(k * phase + 0.31 * k) / (k ** 1.12)
    bow = one_pole_lp(rng.normal(size=len(loc)), 2400.0) * 0.55
    audio[s0:s1] += amp * env * (tone / 3.1 + 0.05 * bow)


def brass_note(audio, start, f0, dur, amp):
    """低音铜管：锯齿+方波混合，低通扫频 320->1200->420Hz + 三次泛音钟形共振。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    u = loc / dur
    env = (1.0 - np.exp(-loc / 0.42)) * np.exp(-1.1 * u)
    phase = 2 * np.pi * f0 * loc
    raw = 0.65 * (2.0 * ((phase / (2 * np.pi)) % 1.0) - 1.0) + 0.35 * np.sign(np.sin(phase))
    cut = 320.0 + 880.0 * np.sin(np.pi * u) ** 2
    a = 1.0 - np.exp(-2.0 * np.pi * cut / SR)
    filt = np.zeros_like(loc)
    acc = 0.0
    for i in range(len(loc)):
        acc += float(a[i]) * (raw[i] - acc)
        filt[i] = acc
    bell = 0.16 * np.sin(3.0 * phase) * np.exp(-2.2 * u)
    audio[s0:s1] += amp * env * (filt * 1.8 + bell)


def water_drop(audio, start, f0, amp):
    """水滴：快速下滑正弦 + 弱二次泛音，短促清脆。"""
    dur = 0.19
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    f = f0 * (1.0 + 1.25 * np.exp(-loc * 22.0))
    phase = 2 * np.pi * np.cumsum(f) / SR
    env = np.exp(-loc * 19.0)
    audio[s0:s1] += amp * env * (np.sin(phase) + 0.18 * np.sin(2 * phase))


def make_bgm(duration, path):
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(SEED)
    ev = events_of(duration)

    # 极缓慢演进的低频底床：两个不可公度漂移，无和弦表、无循环
    t = np.arange(n) / SR
    audio += 0.0075 * (0.65 + 0.35 * np.sin(2 * np.pi * 0.029 * t + 0.6) ** 2) \
        * np.sin(2 * np.pi * ROOT / 2 * t)
    audio += 0.0040 * np.sin(2 * np.pi * ROOT * 1.4983
                             * (1 + 0.0011 * np.sin(2 * np.pi * 0.013 * t)) * t)

    # 弓弦 pad：每个 Thue-Morse 事件起一个长音，分组处移调
    for i, (pos, deg, accent) in enumerate(ev):
        shift = TM[(i * 2 + 3) % len(TM)] * 2
        f0 = pitch(deg + shift) * (1.0 if i % 3 else 0.5)
        bowed_note(audio, pos, f0, 2.4 + 0.7 * TM[(i * 7) % len(TM)],
                   0.105 if accent else 0.078, rng)

    # 低音铜管：稀疏长音，落在分组起点附近
    t_pos = 0.12
    k = 0
    while t_pos < duration - 2.0:
        brass_note(audio, t_pos, pitch(TM[(k * 4) % len(TM)]) / 2,
                   2.1 + 0.6 * TM[(k * 3 + 5) % len(TM)], 0.11)
        t_pos += GROUP * (1.0 + 0.35 * TM[(k * 5 + 1) % len(TM)])
        k += 1

    # 水滴打击：事件间隔由 Thue-Morse 给定，71/8 分组重音加亮
    for i, (pos, deg, accent) in enumerate(ev):
        water_drop(audio, pos + 0.02, pitch(deg) * 2.0,
                   0.10 if accent else 0.055)

    # 收尾与软限幅
    fade = np.ones(n)
    fi = int(0.55 * SR)
    fo = int(1.05 * SR)
    fade[:fi] = np.linspace(0.0, 1.0, fi)
    fade[-fo:] = np.linspace(1.0, 0.0, fo)
    audio = np.tanh(1.45 * audio * fade) / 1.45
    peak = np.max(np.abs(audio)) + 1e-12
    audio = 0.82 * audio / peak
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"配乐生成: {path}  ({duration:.2f}s, Thue-Morse, Eb Dorian)")


def discover_old_bgms():
    found = set()
    for d in _BASE.glob("*/bgm*.wav"):
        found.add(d)
    for d in _BASE.glob("*/*/bgm.wav"):
        found.add(d)
    for d in _BASE.glob("*/*/*bgm*.wav"):
        found.add(d)
    for d in _OLD.glob("manim_*/bgm.wav"):
        found.add(d)
    found.discard(BGM)
    return sorted(found)


_BASE = Path("C:/Users/admin/WorkBuddy")


def _load_mono(path):
    with wave.open(str(path), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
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
        print(f"  vs {p.parent.name}/{p.stem:22s}: {cos:+.4f}")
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else \
        HERE / "media/videos/lhopital_scene/1350p30/Lhopital.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "lhopital_final.mp4"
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
