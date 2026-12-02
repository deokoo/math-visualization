#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""牛顿迭代法成片配乐 ——「PELL-BMelVibe」

三要素与库内旧片均不同：
  - 调性：B 旋律小调上行（B C# D E F# G# A#，B3=246.94）；旧片只有 B 洛克里亚、Bb 大调/多利亚/吕底亚属
  - 音色：颤音琴（电机颤音 + 非谐波金属条泛音）+ 次中音萨克斯（簧片 formant + 气声）
          + 拍手噪声打击（多脉冲卷积）；三者均未用过
  - 结构：√2 连分数渐近分数分母序列 Pell 数（1,2,5,12,29,70,169,408）生成
          事件间隔与音级，73/8 分组重音，全程不循环、持续演进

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
ROOT = 246.94                            # B3
SCALE = [0, 2, 3, 5, 7, 9, 11]           # B melodic minor (ascending)
SEED = 1202
BEAT = 0.245
GROUP = 73.0 / 8.0 * BEAT                # 73/8 分组重音
PELL = [1, 2, 5, 12, 29, 70, 169, 408]   # √2 连分数渐近分数分母


def pitch(deg):
    semi = SCALE[deg % len(SCALE)] + 12 * (deg // len(SCALE))
    return ROOT * 2 ** (semi / 12.0)


def events_of(duration):
    """Pell 数非周期事件流；返回 (pos, deg, accent)。"""
    pos, idx, out = 0.16, 0, []
    while pos < duration - 0.9:
        p = PELL[idx % len(PELL)]
        gap = 0.13 + 0.055 * (p % 7) + 0.02 * ((idx * 3) % 5)
        deg = (PELL[(idx * 3 + 1) % len(PELL)] + idx) % 7
        accent = abs((pos / GROUP) - round(pos / GROUP)) < 0.06
        out.append((pos, deg, accent))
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


def vibraphone_note(audio, start, f0, dur, amp, rng):
    """颤音琴：非谐波金属条 [1,4.1,9.2] + 5.6Hz 电机颤音 + 长衰减。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    u = loc / dur
    env = (1.0 - np.exp(-loc / 0.012)) * np.exp(-1.7 * u)
    vib = 0.0028 * np.sin(2 * np.pi * 5.6 * loc + 0.3)
    phase = 2 * np.pi * np.cumsum(f0 * (1.0 + vib)) / SR
    tone = (np.sin(phase) + 0.30 * np.sin(4.1 * phase + 0.4)
            + 0.13 * np.sin(9.2 * phase + 0.9))
    mod = 1.0 + 0.12 * np.sin(2 * np.pi * 5.6 * loc + 0.3)  # 电机颤音（振幅）
    audio[s0:s1] += amp * env * tone * mod / 1.4


def sax_note(audio, start, f0, dur, amp, rng):
    """次中音萨克斯：簧片谐波 + F1/F2 formant + 气声 + 4.9Hz 颤音。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    u = loc / dur
    env = (1.0 - np.exp(-loc / 0.18)) * np.exp(-0.95 * u)
    vib = 0.005 * np.sin(2 * np.pi * 4.9 * loc + 0.7)
    phase = 2 * np.pi * np.cumsum(f0 * (1.0 + vib)) / SR
    tone = np.zeros_like(loc)
    for k in range(1, 8):
        tone += np.sin(k * phase + 0.2 * k) / (k ** 1.05)
    # 两个共振峰强调（近似萨克斯管膛的 formant）
    f1 = 700.0 + 240.0 * np.sin(np.pi * u)
    a1 = 1.0 - np.exp(-2.0 * np.pi * f1 / SR)
    body = one_pole_lp(tone, f1)
    breath = one_pole_lp(rng.normal(size=len(loc)), 2600.0) * 0.10
    audio[s0:s1] += amp * env * (0.62 * tone + 0.85 * body + breath) / 2.4


def clap(audio, start, amp, rng):
    """拍手：三个错开的短噪声脉冲 + 带通尾音。"""
    dur = 0.16
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    burst = np.zeros_like(loc)
    for off in (0.0, 0.011, 0.023):
        m = (loc >= off) & (loc < off + 0.018)
        burst[m] += rng.normal(size=int(m.sum())) if m.any() else 0.0
    tail = one_pole_lp(rng.normal(size=len(loc)), 1700.0) * np.exp(-loc * 26.0)
    audio[s0:s1] += amp * (0.10 * burst + 0.055 * tail)


def make_bgm(duration, path):
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(SEED)
    ev = events_of(duration)

    # 极缓慢演进的底床：无理数比例漂移，无和弦表、无循环
    t = np.arange(n) / SR
    audio += 0.0068 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.027 * t + 0.5) ** 2) \
        * np.sin(2 * np.pi * ROOT / 2 * t)
    audio += 0.0035 * np.sin(2 * np.pi * ROOT * 1.41421356
                             * (1 + 0.0009 * np.sin(2 * np.pi * 0.017 * t)) * t)

    # 颤音琴：每个 Pell 事件起一个音，分组处移调
    for i, (pos, deg, accent) in enumerate(ev):
        shift = PELL[(i * 5 + 2) % len(PELL)] % 7
        f0 = pitch(deg + shift) * (2.0 if i % 9 == 0 else 1.0)
        vibraphone_note(audio, pos, f0,
                        1.6 + 0.5 * (PELL[(i * 7) % len(PELL)] % 5),
                        0.115 if accent else 0.082, rng)

    # 萨克斯：稀疏长音，落在分组起点附近
    t_pos = 0.20
    k = 0
    while t_pos < duration - 2.0:
        sax_note(audio, t_pos, pitch(PELL[(k * 4) % len(PELL)] % 7) / 2,
                 2.2 + 0.5 * (PELL[(k * 3 + 5) % len(PELL)] % 5), 0.085, rng)
        t_pos += GROUP * (1.0 + 0.3 * (PELL[(k * 5 + 1) % len(PELL)] % 4))
        k += 1

    # 拍手：Pell 间隔，73/8 分组重音加亮
    for i, (pos, deg, accent) in enumerate(ev):
        clap(audio, pos + 0.015, 0.09 if accent else 0.045, rng)

    # 收尾与软限幅
    fade = np.ones(n)
    fi, fo = int(0.5 * SR), int(1.0 * SR)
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
    print(f"配乐生成: {path}  ({duration:.2f}s, Pell convergents, B melodic minor)")


_BASE = Path("C:/Users/admin/WorkBuddy")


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
        HERE / "media/videos/newton_scene/1350p30/Newton.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "newton_method_final.mp4"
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
