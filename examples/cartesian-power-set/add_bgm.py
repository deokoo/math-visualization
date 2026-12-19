#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""笛卡尔积与幂集 配乐 ——「MOTZKIN-GsharpMajorOud」

三要素与库内旧片均不同：
  - 调性：G♯ 大调（G♯ A♯ B♯ C♯ D♯ E♯ F𝄪）/ 主音 G♯4≈415.30
          库内 G♯ 只有和声小调，首次用 G♯ 大调；主旋律置于高音区避开旧片中低音区
  - 音色：乌德琴 oud 弹拨（皮弦非谐波泛音 [1,2,3.05,4.15,5.4] + 双弦微失谐 +
          倚音 portamento + 皮膜低通，手写 4 乐句歌唱性旋律）+ 连续弦乐暖垫
          （多音级微失谐、慢速演进、无触发点）+ 极轻拨弦低音（每乐句一次）
  - 结构：Motzkin 组合数 1,1,2,4,9,21,51,127,323（呼应笛卡尔积/幂集的组合计数）
          生成乐句时值与音级微扰、271/8 分组重音；全程不循环、持续演进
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
if FFMPEG is None:
    import imageio_ffmpeg
    FFMPEG = Path(imageio_ffmpeg.get_ffmpeg_exe())
BGM = HERE / "bgm.wav"

SR = 44100
ROOT = 207.65                        # G#3 基准；主旋律 +12 半音置于 G#4 高音区
SCALE = [0, 2, 4, 5, 7, 9, 11]       # G# 大调（相对根半音）
SEED = 8231
BEAT = 0.25
GROUP = 271.0 / 8.0 * BEAT


def motzkin(n):
    """Motzkin 数 M(n)=M(n-1)+sum_{k=0}^{n-2} M(k)M(n-2-k), M(0)=M(1)=1."""
    m = [1, 1]
    for i in range(2, n):
        v = m[-1]
        for k in range(i - 1):
            v += m[k] * m[i - 2 - k]
        m.append(v)
    return m


MSEQ = motzkin(20)   # 1,1,2,4,9,21,51,127,323,835,...


def pitch(deg, octave=0):
    octv, idx = divmod(int(deg), len(SCALE))
    semi = SCALE[idx] + 12 * (octv + octave)
    return ROOT * (2 ** (semi / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, min(n, int(atk * SR)))
    r = max(1, min(n, int(rel * SR)))
    e[:a] = np.linspace(0, 1, a)
    e[-r:] = np.linspace(1, 0, r)
    return e


def oud_note(audio, start, freq, dur, amp, rng):
    """乌德琴：皮弦非谐波泛音 + 双弦微失谐 + 倚音 portamento + 皮膜低通。"""
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    sig = np.zeros(n)
    # 双弦微失谐（oud 成对琴弦 ±2.5cent）
    for det in (-0.0014, 0.0014):
        for h, g in zip((1, 2, 3.05, 4.15, 5.4), (1.0, 0.48, 0.26, 0.13, 0.06)):
            # 倚音：音高在开头 40ms 从低一个全音滑上来
            slide = np.where(t < 0.04, (t / 0.04) * 0.12, 0.0)
            sig += g * np.sin(2 * np.pi * freq * (1 + det) * (h - slide) * t + h * 0.27)
    # 皮膜低通（一阶，随频率缓降）
    a = 1 - np.exp(-2 * np.pi * (2600 - 900 * min(1.0, freq / 700.0)) / SR)
    lp = np.zeros(n); acc = 0.0
    for i in range(n):
        acc += a * (float(sig[i]) - acc)
        lp[i] = acc
    # 拨片瞬态（极短噪声）
    atk_n = max(1, int(0.008 * SR))
    noise = rng.random(atk_n) - 0.5
    env_n = np.exp(-np.arange(atk_n) / (0.0016 * SR))
    lp[:atk_n] += 0.16 * noise * env_n
    a2 = max(1, int(0.004 * SR))
    lp[:a2] *= np.linspace(0, 1, a2)
    decay = np.exp(-1.95 * t)
    audio[start:start + n] += lp * decay * amp


def string_pad(audio, start, f0, dur, amp, rng):
    """连续弦乐暖垫：多音级微失谐慢速演进，无触发点。"""
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    ph = rng.random() * 6.28
    sig = np.zeros(n)
    for det, w in [(-0.0011, 0.5), (0.0, 0.72), (0.0015, 0.5)]:
        for h in range(1, 7):
            sig += w / (h ** 1.3) * np.sin(2 * np.pi * f0 * (1 + det) * h * t + ph + 0.37 * h)
    a = 1 - np.exp(-2 * np.pi * 1180 / SR)
    lp = np.zeros(n); acc = 0.0
    for i in range(n):
        acc += a * (float(sig[i]) - acc)
        lp[i] = acc
    vib = 1.0 + 0.0038 * np.sin(2 * np.pi * 4.3 * t + ph)
    audio[start:start + n] += lp * vib * _env(n, 2.0, 2.6) * amp


def pizz_bass(audio, start, freq, amp, rng):
    """极轻拨弦低音：每乐句一次，温暖不抢主旋律。"""
    dur = 1.5
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for h, g in zip((1, 2, 3, 4.03), (1.0, 0.3, 0.15, 0.06)):
        sig += g * np.sin(2 * np.pi * freq * h * t)
    sig *= np.exp(-3.1 * t)
    audio[start:start + n] += sig * amp * 0.05


# 4 乐句 × 手写 G♯ 大调度数旋律（高音区 octave=1），级进为主，有歌唱性
PHRASES = [
    [0, 2, 4, 2, 0, 6, 5, 4, 2, 0],
    [4, 5, 7, 5, 4, 2, 4, 2, 0, 0],
    [7, 9, 11, 9, 7, 5, 7, 5, 4, 2],
    [4, 2, 0, 2, 4, 5, 4, 2, 0, 0],
]


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    audio = np.zeros(int(duration * SR))

    # 弦乐暖垫：连续演进的和声床（高音区，避开旧片中低音持续层）
    cursor = 0.0
    ci = 0
    while cursor < duration:
        deg = 3 + (ci % 4) * 2
        f0 = pitch(deg, octave=1) / 2.0
        dur = 6.5 + 1.1 * (MSEQ[ci % len(MSEQ)] % 4) / 4.0
        string_pad(audio, int(cursor * SR), f0, dur, 0.078, rng)
        cursor += dur * 0.72
        ci += 1

    # 乌德琴主旋律：4 乐句，音级/时值由 Motzkin 数轻微起伏
    t = 0.7
    k = 0
    for phrase in PHRASES:
        for j, deg in enumerate(phrase):
            if t >= duration - 0.4:
                break
            f0 = pitch(deg, octave=1)
            mv = MSEQ[k % len(MSEQ)] % 5
            gap = BEAT * (1.25 + 0.11 * mv)
            accent = (k % 22 == 0)
            oud_note(audio, int(t * SR), f0, 1.15, 0.14 if accent else 0.105, rng)
            if j % 4 == 3:
                oud_note(audio, int((t + gap * 0.55) * SR), f0, 0.8, 0.045, rng)
            k += 1
            t += gap
        if t < duration - 0.4:
            pizz_bass(audio, int(t * SR), pitch(phrase[0] - 7, octave=0), 0.9, rng)
        t += 0.55

    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / peak * 0.80
    audio = np.tanh(audio * 1.02) * 0.92
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"配乐已生成: {path} ({duration:.1f}s)")


def discover_old_bgms():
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
    worst_name = ""
    old = discover_old_bgms()
    for p in old:
        y = _load_mono(p)[::step]
        m = min(len(x), len(y))
        a, b = x[:m] - x[:m].mean(), y[:m] - y[:m].mean()
        cos = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
        if abs(cos) > worst:
            worst, worst_name = abs(cos), "%s/%s" % (p.parent.name, p.stem)
    print(f"  共检验 {len(old)} 部旧片，最大 |cos| = {worst:.4f} ({worst_name}) "
          f"→ {'通过 (<0.1)' if worst < 0.1 else '未通过'}")
    xx = _load_mono(path, seconds=30)
    a = 1 - np.exp(-2 * np.pi * 4000 / SR)
    lp = np.zeros(len(xx)); acc = 0.0
    for i in range(len(xx)):
        acc += a * (float(xx[i]) - acc); lp[i] = acc
    z = lp[::8]
    z = z - z.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[:len(z)]
    ac /= ac[0] + 1e-12
    lo, hi = int(0.4 * SR / 8), len(ac) // 2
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "cart_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "cartesian_power_set_final.mp4"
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
