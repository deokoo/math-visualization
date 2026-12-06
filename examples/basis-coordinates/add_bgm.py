#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""基与坐标变换 配乐 ——「FOLDING-GsharpHarmMin」

三要素与库内旧片均不同：
  - 调性：G♯ 和声小调（G♯ A♯ B C♯ D♯ E F𝄪）/ G♯3 = 207.65（库内首次使用该调性与基频）
  - 音色：波形折叠 pad（三路慢相位漂移正弦经 drive 1.6→4.2 非线性折叠 + 级联低通）
          + 陶瓷轻击（非谐波模态 [1,3.14,6.28,9.42] + 快衰减）
          + 低频差拍层（两条微失谐低八度正弦缓慢拍频）
  - 结构：Collatz 3n+1 停时序列 t(n) 生成事件间隔与音级，157/8 分组重音，
          折叠深度随全片单调演进，全程不循环。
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
ROOT = 207.65                          # G#3
SCALE = [0, 2, 3, 5, 7, 8, 11]         # G# harmonic minor
SEED = 1601
BEAT = 0.25
GROUP = 157.0 / 8.0 * BEAT             # 157/8 分组重音


def collatz_steps(n, cap=400):
    k = 0
    while n != 1 and k < cap:
        n = 3 * n + 1 if n % 2 else n // 2
        k += 1
    return k


COLLATZ = [collatz_steps(n) for n in range(1, 129)]


def pitch(deg):
    octv, idx = divmod(int(deg), len(SCALE))
    semi = SCALE[idx] + 12 * octv
    return ROOT * (2 ** (semi / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, min(n, int(atk * SR)))
    r = max(1, min(n, int(rel * SR)))
    e[:a] = np.linspace(0, 1, a)
    e[-r:] = np.linspace(1, 0, r)
    return e


def folding_pad(audio, start, f0, dur, amp, drive, rng):
    """波形折叠：三路慢漂移正弦 -> sin(phase*drive) 折叠 -> 时变一阶低通。"""
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    seg = np.zeros(n)
    for j, det in enumerate((-9.0, 0.0, 11.0)):
        f = f0 * (2 ** (det / 1200.0))
        ph = 2 * np.pi * f * t + rng.random() * 6.28
        ph += 0.16 * np.sin(2 * np.pi * (0.031 + 0.007 * j) * t)
        seg += np.sin(ph * drive)
    seg /= 3.0
    # 折叠深度随乐句演进（drive 越大谐波越密），级联两节低通柔化
    cut = 520 + 2400 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.043 * t + f0 * 0.002))
    a = np.clip(cut / (SR / 2), 0.01, 0.7)
    lp = np.zeros(n)
    for i in range(1, n):
        ai = float(a[i])
        lp[i] = lp[i - 1] + ai * (seg[i] - lp[i - 1])
    lp2 = np.zeros(n)
    for i in range(1, n):
        lp2[i] = 0.82 * lp2[i - 1] + 0.18 * lp[i]
    audio[start:start + n] += lp2 * _env(n, 0.9, 1.5) * amp


def ceramic_tap(audio, start, rng, amp):
    """陶瓷轻击：非谐波模态 [1,3.14,6.28,9.42] + 极快瞬态与短余振。"""
    base = pitch(21 + rng.integers(0, 7))
    dur = 0.9 + 0.5 * rng.random()
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for m, a in zip((1.0, 3.14, 6.28, 9.42), (1.0, 0.34, 0.16, 0.07)):
        sig += a * np.sin(2 * np.pi * base * m * t + rng.random() * 6.28)
    sig += 0.12 * (rng.random(n) - 0.5) * np.exp(-46 * t)
    audio[start:start + n] += sig * np.exp(-6.8 * t) * amp * 0.13


def low_beat(audio, start, f0, dur, amp):
    """低频差拍层：低八度双音微失谐，拍频随进度缓慢变化。"""
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    beat = 0.21 + 0.13 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.017 * t))
    sig = np.sin(2 * np.pi * (f0 / 2) * t) + np.sin(2 * np.pi * (f0 / 2 + beat) * t)
    audio[start:start + n] += sig * _env(n, 1.6, 2.0) * amp * 0.5


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    audio = np.zeros(int(duration * SR))

    # 持续演进的折叠 pad：drive 从 1.6 单调升到 4.2，永不回到同一频谱
    cursor = 0.0
    for k in range(16):
        frac = k / 15.0
        deg = 7 + int(COLLATZ[k % len(COLLATZ)] % 7) + (2 if frac > 0.62 else 0)
        f0 = pitch(deg)
        dur = 5.2 + 2.6 * (COLLATZ[(k * 5) % len(COLLATZ)] % 7) / 6.0
        folding_pad(audio, int(cursor * SR), f0, dur, 0.105, 1.6 + 2.6 * frac, rng)
        cursor += dur * 0.66

    # 低频差拍铺底（三节点，音符不同，避免循环）
    for j, deg in enumerate((0, 3, 7)):
        low_beat(audio, int((0.4 + j * 7.3) * SR), pitch(deg),
                 min(9.0, duration - 0.4 - j * 7.3), 0.075)

    # Collatz 停时序列事件：间隔 / 音级 / 重音全部由 t(n) 决定
    t = 1.1
    k = 0
    while t < duration - 0.8:
        c = COLLATZ[k % len(COLLATZ)]
        gap = 0.42 + 0.021 * c + 0.11 * rng.random()
        accent = (k % 19 == 0)
        deg = 14 + (c % 7) + 7 * (k % 3 == 0)
        ceramic_tap(audio, int(t * SR), rng, 0.95 if accent else 0.55)
        if accent:
            folding_pad(audio, int(t * SR), pitch(deg), 1.6 + 0.4 * rng.random(),
                        0.07, 2.8 + 0.9 * rng.random(), rng)
        t += gap
        k += 1

    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / peak * 0.82
    audio = np.tanh(audio * 1.18) * 0.9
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "basis_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "basis_coordinates_final.mp4"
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
