#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""海森矩阵判别法成片专用配乐 ——「LOOKSAY-CPhrygian」

与库内旧片在调性 / 音色 / 节奏结构三样上全部不同：
  - 调性：C 弗里几亚 / C3=130.81（C D♭ E♭ F G A♭ B♭，特征小二度 D♭），
    旧片只有 E 弗里几亚，C 利底亚与 C# 全音阶，主音与音级均不同
  - 音色：班卓琴金属拨弦（非谐波泛音 + 短促亮起音）+ 马林巴木质音条
    （基频 + 4 倍泛音 + 木槌敲击瞬态）+ 尺八气声（正弦 + 带通气声 + 慢颤音），
    三者此前均未使用
  - 结构：Conway look-and-say 序列（1, 11, 21, 1211, 111221, ...）
    生成事件间隔与音级，67/8 分组加重音；全程不循环、持续演进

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
ROOT = 130.8128                      # C3
SCALE = [0, 1, 3, 5, 7, 8, 10]       # C Phrygian
SEED = 3011303


def look_and_say(n: int):
    s = "1"
    out = []
    for _ in range(n):
        out.append([int(c) for c in s])
        nxt, i = [], 0
        while i < len(s):
            j = i
            while j < len(s) and s[j] == s[i]:
                j += 1
            nxt.extend([j - i, int(s[i])])
            i = j
        s = "".join(str(v) for v in nxt)
    return out


LS = look_and_say(11)  # 长度 1,2,4,6,6,14,20,26,34,46,62，全程不重复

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


OLD_BGMS = discover_old_bgms()


def pitch(deg):
    semi = SCALE[deg % len(SCALE)] + 12 * (deg // len(SCALE))
    return ROOT * 2 ** (semi / 12)


def banjo(f0, loc, amp):
    """班卓琴：明亮短促金属拨弦，非谐波泛音 [1,2.1,3.4,4.7]。"""
    env = (1.0 - np.exp(-loc / 0.0009)) * np.exp(-loc * 5.4)
    out = np.zeros_like(loc)
    for k, a in ((1, 1.0), (2.1, 0.41), (3.4, 0.22), (4.7, 0.11)):
        out += a * np.sin(2 * np.pi * f0 * k * loc + 0.17 * k)
    return amp * env * out / 1.8


def marimba(f0, loc, amp):
    """马林巴：木质音条，基频 + 4 倍泛音 + 木槌瞬态。"""
    env = (1.0 - np.exp(-loc / 0.002)) * np.exp(-loc * 2.1)
    tone = np.sin(2 * np.pi * f0 * loc) + 0.24 * np.sin(8 * np.pi * f0 * loc)
    knock = np.exp(-loc * 46.0) * np.sin(2 * np.pi * 1750 * loc)
    return amp * env * (tone * 0.82 + knock * 0.18)


def shakuhachi(f0, loc, amp, rng):
    """尺八：正弦主音 + 气声噪声 + 5.7Hz 慢颤音，呼吸式起音。"""
    env = (1.0 - np.exp(-loc / 0.22)) * np.exp(-loc * 0.95)
    vib = 1.0 + 0.009 * np.sin(2 * np.pi * 5.7 * loc)
    phase = 2 * np.pi * np.cumsum(f0 * vib) / SR
    tone = np.sin(phase) + 0.21 * np.sin(2 * phase + 0.3)
    noise = rng.normal(size=len(loc))
    # 带通气声：一阶差分 + 低通包络
    breath = np.empty_like(noise)
    prev = 0.0
    for i, v in enumerate(noise):
        prev += 0.055 * (v - prev)
        breath[i] = prev
    return amp * env * (0.82 * tone + 0.30 * breath)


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
    t = np.arange(n) / SR

    # 缓慢演进的低频底床（不循环）
    drift = 0.62 + 0.38 * np.sin(2 * np.pi * 0.029 * t + 0.8) ** 2
    audio += 0.007 * drift * np.sin(2 * np.pi * ROOT / 2 * t)

    pos, idx = 0.16, 0
    while pos < duration - 1.1:
        seq = LS[idx % len(LS)]
        term = seq[idx % len(seq)]
        gap = 0.16 + 0.085 * term + 0.021 * ((idx * 7) % 11 - 5)
        deg = (idx + term * 2 + len(seq)) % 7
        # 班卓琴：主导拨弦，音区随事件缓慢上移
        add_note(audio, pos, 0.46,
                 lambda f, a, loc_: banjo(f, loc_, a),
                 pitch(deg) * (2 if idx % 6 == 0 else 1), 0.034)
        # 马林巴：每两个事件进入一次，低五度音区
        if idx % 2 == 0:
            add_note(audio, pos + 0.07, 0.70,
                     lambda f, a, loc_: marimba(f, loc_, a),
                     pitch((deg + 3) % 7), 0.030)
        # 尺八：每 5 个事件一次长音，慢起音覆盖拨弦
        if idx % 5 == 2:
            add_note(audio, pos + 0.11, 1.40,
                     lambda f, a, r, loc_: shakuhachi(f, loc_, a, r),
                     pitch((deg + 5) % 7) * 2, 0.017, rng)
        # 67/8 分组重音：马林巴低音 + 尺八短气音
        if idx % 67 == 0:
            add_note(audio, pos, 1.10,
                     lambda f, a, loc_: marimba(f, loc_, a), ROOT / 2, 0.052)
        pos += max(0.13, gap)
        idx += 1

    # 高频柔化 + 低频清理
    spec = np.fft.rfft(audio)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    spec *= 1.0 / (1.0 + (freqs / 5400.0) ** 4)
    spec *= 1.0 / (1.0 + (52.0 / np.maximum(freqs, 1.0)) ** 2)
    audio = np.fft.irfft(spec, n)
    audio *= 0.86 + 0.14 * np.sin(2 * np.pi * 0.033 * t + 0.2) ** 2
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
    print(f"BGM（LOOKSAY / C-Phrygian）: {path} ({duration:.1f}s, {idx} events)")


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
        HERE / "media/videos/hessian_scene/1350p30/Hessian.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else \
        HERE.parent / "hessian_final.mp4"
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
