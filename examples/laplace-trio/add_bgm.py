#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""拉普拉斯算子三方程成片专用配乐 ——「KOLAK-HarpsiPan」

与库内旧片在调性 / 音色 / 节奏结构三样上全部不同：
  - 调性：D 多利亚 / D3=146.83（D E F G A B C），与旧片 D 小调五声、
    D 半音阶不同
  - 音色：羽管键琴（明亮奇次泛音拨弦）+ 排箫气声（正弦 + 气声噪
    声 + 颤音）+ 低频膜鼓；此前未用过羽管键琴与排箫
  - 结构：Kolakoski 自描述序列（1,2,2,1,1,2,...）生成非周期事件间隔
    与音级，59/8 分组加重音；不循环、持续演进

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
ROOT = 146.8318                     # D3
SCALE = [0, 2, 3, 5, 7, 9, 10]      # D Dorian
SEED = 301130
KOLAKOFSKI = [1, 2, 2, 1, 1, 2, 1, 1, 2, 2, 1, 2, 2, 1, 1, 2,
              2, 1, 2, 2, 1, 1, 2, 1, 1, 2, 2, 1, 2, 2, 1, 1,
              2, 1, 1, 2, 2, 1, 2, 2, 1, 1, 2, 2, 1, 2, 1, 1]

_BASE = Path("C:/Users/admin/WorkBuddy")


def discover_old_bgms():
    found = set()
    for d in _BASE.glob("*/bgm*.wav"):
        found.add(d)
    for d in _BASE.glob("*/*/bgm.wav"):
        found.add(d)
    # 覆盖 pde_bgm / plasma_bgm / chaos_bgm 等非标准命名及仓库副本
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


def harpsichord(f0, loc, amp):
    """羽管键琴：明亮泛音拨弦，快衰减、无渐强。"""
    env = (1.0 - np.exp(-loc / 0.0015)) * np.exp(-loc * 3.25)
    out = np.zeros_like(loc)
    for k in (1, 2, 3, 4, 5, 6):
        out += (1.0 / k ** 0.72) * np.sin(2 * np.pi * f0 * k * loc + 0.23 * k)
    return amp * env * out / 2.9


def pan_flute(f0, loc, amp, rng):
    """排箫：正弦主音 + 气声噪声 + 4.9Hz 颤音，慢起音。"""
    env = (1.0 - np.exp(-loc / 0.13)) * np.exp(-loc * 1.35)
    vib = 1.0 + 0.0041 * np.sin(2 * np.pi * 4.9 * loc)
    phase = 2 * np.pi * np.cumsum(f0 * vib) / SR
    tone = np.sin(phase) + 0.17 * np.sin(2 * phase + 0.4)
    noise = rng.normal(size=len(loc))
    # 简易带通：一阶差分近似气声高频
    breath = noise[1:] - noise[:-1]
    breath = np.concatenate(([breath[0]], breath))
    return amp * env * (0.86 * tone + 0.14 * breath * 0.05)


def low_drum(loc, amp, rng):
    """低频膜鼓：下滑正弦 + 低通噪声。"""
    env = np.exp(-loc * 8.5)
    sweep = np.sin(2 * np.pi * np.cumsum(125.0 - 78.0 * loc) / SR) * env
    noise = rng.normal(size=len(loc))
    y = np.zeros_like(noise)
    prev = 0.0
    for i, v in enumerate(noise):
        prev += 0.13 * (v - prev)
        y[i] = prev
    return amp * (0.78 * sweep + 0.22 * y * env)


def add_note(audio, start, dur, fn, *args):
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    audio[s0:s1] += fn(*args, loc)


def make_bgm(duration: float, path: Path) -> None:
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(SEED)

    # 缓慢演进的低频底床（不循环）
    t = np.arange(n) / SR
    drift = 0.6 + 0.4 * np.sin(2 * np.pi * 0.037 * t + 0.3) ** 2
    audio += 0.008 * drift * np.sin(2 * np.pi * ROOT / 2 * t)

    pos = 0.14
    idx = 0
    while pos < duration - 1.1:
        term = KOLAKOFSKI[idx % len(KOLAKOFSKI)]
        gap = 0.19 + 0.26 * term + 0.035 * ((idx % 7) - 3)
        deg = (idx * 2 + term) % 7
        # 羽管键琴：两句交替，音区随事件缓慢上移
        add_note(audio, pos, 0.72,
                 lambda f, a, loc_: harpsichord(f, loc_, a),
                 pitch(deg) * (2 if idx % 5 == 0 else 1), 0.030)
        # 排箫：隔一个事件进入，长音覆盖拨弦
        if idx % 2 == 1:
            add_note(audio, pos + 0.06, 1.15,
                     lambda f, a, r, loc_: pan_flute(f, loc_, a, r),
                     pitch((deg + 3) % 7) * 2, 0.018, rng)
        # 59/8 分组重音 + Kolakoski 短敲击
        if idx % 59 == 0:
            add_note(audio, pos, 0.42,
                     lambda a, r, loc_: low_drum(loc_, a, r), 0.052, rng)
        elif term == 2 and idx % 5 == 2:
            add_note(audio, pos + 0.12, 0.24,
                     lambda a, r, loc_: low_drum(loc_, a, r), 0.016, rng)
        pos += gap
        idx += 1

    # 高频柔化 + 低频清理
    spec = np.fft.rfft(audio)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    spec *= 1.0 / (1.0 + (freqs / 6200.0) ** 4)
    spec *= 1.0 / (1.0 + (55.0 / np.maximum(freqs, 1.0)) ** 2)
    audio = np.fft.irfft(spec, n)

    audio *= 0.87 + 0.13 * np.sin(2 * np.pi * 0.043 * t + 0.6) ** 2
    fi, fo = int(0.7 * SR), int(1.4 * SR)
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
    print(f"BGM（KOLAK / D-Dorian）: {path} ({duration:.1f}s, {idx} events)")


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
        HERE / "media/videos/laplace_trio_scene/1350p30/LaplaceTrio.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else \
        HERE.parent / "laplace_trio_final.mp4"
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
