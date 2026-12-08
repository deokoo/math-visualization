#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""奇异值分解入门 配乐 ——「HYSERES-CSharpDorian」

三要素与库内旧片均不同：
  - 调性：C♯ 多利亚（C♯ D♯ E F♯ G♯ A♯ B）/ C♯3 = 138.59（库内 C♯ 只有自然小调与全音阶）
  - 音色：磁滞簧片 pad（正弦激励经 tanh 迟滞非线性 + 时变滤波，提高一个八度至 C♯4 音区，合成范式全新）
          + 共鸣板拨奏（非谐波模态 [1,2.14,3.87,6.11] + 延迟同感弦）
          + 铁链抖动（高通噪声 + 金属片慢共振）
  - 结构：Ulam 序列（唯一两数和表示）生成事件间隔与音级，173/8 分组重音，
          迟滞驱动度随全片单调演进，全程不循环。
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
ROOT = 138.59                         # C#3
SCALE = [0, 2, 3, 5, 7, 9, 10]        # C# Dorian
SEED = 1701
BEAT = 0.25
GROUP = 173.0 / 8.0 * BEAT


def ulam_sequence(count=180):
    seq = [1, 2]
    candidate = 3
    while len(seq) < count:
        reps = 0
        for i in range(len(seq)):
            for j in range(i + 1, len(seq)):
                s = seq[i] + seq[j]
                if s == candidate:
                    reps += 1
                    if reps > 1:
                        break
            if reps > 1:
                break
        if reps == 1:
            seq.append(candidate)
        candidate += 1
    return seq


ULAM = ulam_sequence()


def pitch(deg):
    octv, idx = divmod(int(deg), len(SCALE))
    return ROOT * (2 ** ((SCALE[idx] + 12 * octv) / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, min(n, int(atk * SR)))
    r = max(1, min(n, int(rel * SR)))
    e[:a] = np.linspace(0, 1, a)
    e[-r:] = np.linspace(1, 0, r)
    return e


def hysteresis_pad(audio, start, f0, dur, amp, drive, rng):
    """磁滞簧片：正弦激励 -> tanh 记忆非线性 -> 时变一阶低通，频谱随 drive 演进。"""
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    ph0 = rng.random() * 6.28
    x = np.sin(2 * np.pi * f0 * t + ph0 + 0.14 * np.sin(2 * np.pi * 0.037 * t))
    x += 0.28 * np.sin(4 * np.pi * f0 * t + 0.6 * np.sin(2 * np.pi * 0.051 * t))
    y = np.zeros(n)
    prev = 0.0
    cut = 760 + 1650 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.029 * t))
    a = np.clip(cut / (SR / 2), 0.01, 0.7)
    lp = 0.0
    for i in range(n):
        d = drive * (1.0 + 0.16 * np.sin(2 * np.pi * 0.019 * t[i]))
        z = np.tanh(d * (float(x[i]) - 0.58 * prev))
        y[i] = z
        prev = z
        lp += float(a[i]) * (z - lp)
        y[i] = lp
    audio[start:start + n] += y * _env(n, 0.85, 1.35) * amp


def resonant_pluck(audio, start, rng, amp):
    """共鸣板拨奏：非谐波模态 + 延迟同感弦耦合。"""
    base = pitch(14 + rng.integers(0, 7))
    dur = 1.5 + 0.7 * rng.random()
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for m, a in zip((1.0, 2.14, 3.87, 6.11), (1.0, 0.41, 0.19, 0.08)):
        sig += a * np.sin(2 * np.pi * base * m * t + rng.random() * 6.28)
    sig += 0.10 * (rng.random(n) - 0.5) * np.exp(-85 * t)
    sig *= np.exp(-3.4 * t)
    d = int(0.19 * SR)
    if d < n:
        sig[d:] += 0.32 * sig[:-d] * np.exp(-np.arange(n - d) / (0.55 * SR))
    audio[start:start + n] += sig * amp * 0.11


def iron_chain(audio, start, rng, amp):
    """铁链抖动：高通噪声击打 + 金属片慢共振，起振渐强。"""
    dur = 1.1 + 0.9 * rng.random()
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    noise = rng.random(n) - 0.5
    # 一阶高通
    hp = np.zeros(n)
    prev = 0.0
    for i in range(n):
        v = float(noise[i]) - prev + 0.92 * hp[i - 1] if i else float(noise[i]) - prev
        hp[i] = v
        prev = float(noise[i])
    base = 360 + 180 * rng.random()
    sig = 0.20 * hp
    for m, a in zip((1.0, 1.87, 2.63), (0.42, 0.22, 0.11)):
        sig += a * np.sin(2 * np.pi * base * m * t + rng.random() * 6.28)
    swell = np.minimum(1.0, t / 0.42) * np.exp(-1.85 * t)
    audio[start:start + n] += sig * swell * amp * 0.085


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    audio = np.zeros(int(duration * SR))

    # 持续演进的迟滞簧片 pad：驱动度从 1.1 单调升到 3.6，永不回到同一频谱
    cursor = 0.0
    for k in range(15):
        frac = k / 14.0
        u = ULAM[k]
        deg = 4 + (u % 7) + (2 if frac > 0.58 else 0)
        f0 = pitch(deg) * 2.0                 # 迟滞簧片垫提高一个八度，避开 PDE 旧片的同音区谐波垫
        dur = 4.4 + 2.3 * (ULAM[(k * 7) % len(ULAM)] % 9) / 8.0
        hysteresis_pad(audio, int(cursor * SR), f0, dur, 0.085, 1.7 + 2.5 * frac, rng)
        cursor += dur * 0.63

    # Ulam 唯一和事件：间隔、音级、重音均由序列决定
    t = 0.9
    k = 0
    while t < duration - 0.6:
        u = ULAM[k % len(ULAM)]
        gap = 0.31 + 0.0085 * u + 0.11 * rng.random()
        accent = (k % 21 == 0)
        if k % 3 == 0:
            resonant_pluck(audio, int(t * SR), rng, 1.25 if accent else 0.82)
        else:
            iron_chain(audio, int(t * SR), rng, 1.15 if accent else 0.70)
        if accent and k % 42 == 0:
            hysteresis_pad(audio, int(t * SR), pitch(7 + (u % 7)) * 2.0,
                           1.8 + 0.6 * rng.random(), 0.055, 3.0 + 0.7 * rng.random(), rng)
        t += gap
        k += 1

    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / peak * 0.82
    audio = np.tanh(audio * 1.12) * 0.9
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
    worst_name = ""
    old = discover_old_bgms()
    for p in old:
        y = _load_mono(p)[::step]
        m = min(len(x), len(y))
        a, b = x[:m] - x[:m].mean(), y[:m] - y[:m].mean()
        cos = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
        if abs(cos) > worst:
            worst, worst_name = abs(cos), "%s/%s" % (p.parent.name, p.stem)
        print(f"  vs {p.parent.name}/{p.stem:24s}: {cos:+.4f}")
    print(f"  共检验 {len(old)} 部旧片，最大 |cos| = {worst:.4f} ({worst_name}) "
          f"→ {'通过 (<0.1)' if worst < 0.1 else '未通过'}")
    z = x - x.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[:len(z)]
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "svd_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "svd_intro_final.mp4"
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
