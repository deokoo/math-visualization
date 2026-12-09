#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""张成空间与线性相关 配乐 ——「SIDON-DPhrygianFlute」

三要素与库内旧片均不同：
  - 调性：D 弗里几亚（D E♭ F G A B♭ C，特征小二度 E♭），D3 = 146.83Hz
           （库内 D 调式仅有小调五声、半音阶、多利亚、混合利底亚，无弗里几亚）
  - 音色：数字波导长笛（延迟线共振 + 吹气噪声 + 6Hz 颤音 + 慢起）+
          竖琴滑音（Karplus-Strong 延迟线 + 沿音阶 glissando）+
          玻璃珠滚动噪声簇（高通噪声 + 非谐波玻璃共振）
  - 结构：Mian–Chowla Sidon 贪心序列（两两和互异）生成事件间隔与音级，
          191/8 分组重音 + 缓慢演进气声层，全程不循环。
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
ROOT = 146.83                                # D3
SCALE = [0, 1, 3, 5, 7, 8, 10]               # D phrygian (♭2 = E♭ = 1 semitone)
SEED = 1811
BEAT = 0.25
GROUP = 191.0 / 8.0 * BEAT
MC_N = 256


def mian_chowla(n):
    """Mian–Chowla Sidon 集：a(1)=1，a(k) 为最小使所有两两和互异的正整数。"""
    seq = [1]
    sums = {2}
    while len(seq) < n:
        c = seq[-1] + 1
        while True:
            good = (2 * c not in sums) and all((c + s) not in sums for s in seq)
            if good:
                seq.append(c)
                sums.add(2 * c)
                for s in seq[:-1]:
                    sums.add(c + s)
                break
            c += 1
    return seq


MC = mian_chowla(MC_N)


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


def flute_stream(audio, deg_seq, rng):
    """贯穿全曲的连续长笛流：频率由 Sidon 序列分段、段间平滑滑音，
    无重复触发（因此无自相关周期）；吹气噪声 + 6Hz 颤音 + 音高持续漂移。"""
    n = len(audio)
    t = np.arange(n) / SR
    # 频率轨迹：每段一个 Sidon 音级，段间 0.8s 平滑过渡
    seg = n // (len(deg_seq) + 1) + 1
    freqs = np.zeros(n)
    for i in range(len(deg_seq) + 1):
        f0 = pitch(deg_seq[i % len(deg_seq)])
        s, e = i * seg, min(n, (i + 1) * seg)
        freqs[s:e] = f0
    # 平滑
    k = np.ones(21) / 21.0
    freqs = np.convolve(np.pad(freqs, (10, 10), mode="edge"), k, mode="valid")[:n]
    freqs *= 1.0 + 0.0035 * np.sin(2 * np.pi * 0.21 * t)
    ph = 2 * np.pi * np.cumsum(freqs) / SR
    tone = np.sin(ph) + 0.13 * np.sin(3 * ph + 0.3) + 0.06 * np.sin(5.07 * ph + 1.1)
    # 吹气噪声
    noise = rng.standard_normal(n)
    bp = np.zeros(n)
    beta = min(0.5, 1 - 1800.0 / SR)
    for i in range(1, n):
        bp[i] = beta * (bp[i - 1] + noise[i] - noise[i - 1])
    breath = 0.05 * bp * (0.85 + 0.30 * np.sin(2 * np.pi * 0.83 * t + rng.random()))
    env = (1 - np.exp(-t / 0.6)) * (0.92 + 0.08 * np.sin(2 * np.pi * 0.057 * t))
    audio[:] += (tone + breath) * env * 0.055


def harp_gliss(audio, start, f0, amp, rng):
    """竖琴滑音：Karplus-Strong 拨弦 + 沿 E 利底亚音阶向上滑 4 音。"""
    n0 = int(1.9 * SR)
    if start + n0 > len(audio):
        n0 = len(audio) - start
    if n0 <= 0:
        return
    t = np.arange(n0) / SR
    # 滑音频率：从 f0 起沿音阶上行 4 级
    steps = [0, 2, 4, 6]
    seg = n0 // len(steps)
    total = np.zeros(n0)
    for si, st in enumerate(steps):
        s = si * seg
        L = min(seg, n0 - s)
        if L <= 0:
            continue
        f = pitch(divmod(int(round((np.log2(f0 / ROOT)) * 12)), 12)[0] + 7 + st)
        f = min(f, 1400.0)
        D = max(8, int(SR / f))
        buf = rng.standard_normal(D) * np.exp(-np.arange(D) / (D * 0.45))
        out = np.zeros(L)
        for i in range(L):
            idx = i % D
            v = buf[idx]
            nxt = buf[(idx + 1) % D]
            out[i] = v
            buf[idx] = 0.5 * (v + nxt) * 0.997
        env = np.exp(-np.arange(L) / (0.42 + 0.18 * rng.random()))
        total[s:s + L] += out * env
    audio[start:start + n0] += total * _env(n0, 0.002, 0.05) * amp * 0.085


def glass_roll(audio, start, amp, rng):
    """玻璃珠滚动：高通噪声簇 + 非谐波玻璃共振 [1,2.41,4.13]，短促轻击。"""
    n = int(0.34 * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    hp = noise - np.concatenate(([0.0], noise[:-1]))
    body = (np.sin(2 * np.pi * 2340 * t) + 0.5 * np.sin(2 * np.pi * 5640 * t)
            + 0.28 * np.sin(2 * np.pi * 9670 * t))
    env = np.exp(-t / 0.055)
    audio[start:start + n] += (hp * 0.5 + body * 0.34) * env * amp * 0.07


def evolving_air(audio, rng):
    """缓慢演进的低频气声层：非公度调制的带通噪声，打散自相关周期。"""
    n = len(audio)
    t = np.arange(n) / SR
    noise = rng.standard_normal(n)
    lp = np.zeros(n)
    alpha = 0.018
    for i in range(1, n):
        lp[i] = lp[i - 1] + alpha * (noise[i] - lp[i - 1])
    mod = 0.5 + 0.5 * np.sin(2 * np.pi * 0.037 * t + 0.7 * np.sin(2 * np.pi * 0.011 * t))
    audio[:] += lp * mod * 0.055


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    audio = np.zeros(int(duration * SR))

    # 长笛流：贯穿全曲的连续演进层（无重复触发 → 无自相关周期）
    deg_seq = [5 + (MC[(k * 7) % MC_N] % 9) for k in range(48)]
    flute_stream(audio, deg_seq, rng)
    evolving_air(audio, rng)

    # 竖琴滑音：Sidon 间隔 + 随机抖动，191/8 分组重音
    t = 0.5
    k = 0
    while t < duration - 1.6:
        gap = 0.45 + 1.15 * (MC[k % MC_N] % 17) / 17.0 + 0.22 * rng.random()
        accent = (k % 23 == 0)
        deg = 7 + (MC[(k * 3) % MC_N] % 12)
        f0 = pitch(deg)
        harp_gliss(audio, int(t * SR), f0, 0.75 + 0.4 * rng.random() if not accent else 1.1, rng)
        t += gap
        k += 1

    # 玻璃珠滚动：分组边界 + Sidon 条件
    for j in range(int(duration / GROUP) + 1):
        tc = j * GROUP
        if tc < duration - 0.3 and (MC[(j * 11) % MC_N] % 5) in (0, 2):
            glass_roll(audio, int(tc * SR), 0.9, rng)
            glass_roll(audio, int((tc + 0.16) * SR), 0.6, rng)

    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / peak * 0.84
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
    # 自相关：整曲先低通到 4kHz（感知相关频段）再以 step=4 降采样，
    # 避免高频（玻璃珠 9kHz）在降采样时混叠出伪周期峰。
    ac_step = 4
    full = _load_mono(path, seconds=10**6)
    # 一阶低通 fc≈4kHz
    alpha_lp = 1.0 - np.exp(-2 * np.pi * 4000.0 / SR)
    y = np.zeros_like(full)
    acc = 0.0
    for i in range(len(full)):
        acc += alpha_lp * (full[i] - acc)
        y[i] = acc
    z = y[::ac_step]
    z = z - z.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2, n=len(z))[: len(z)]
    ac /= ac[0] + 1e-12
    lo, hi = int(0.4 * SR / ac_step), len(ac) // 2  # 最长检到半曲，排除 FFT 边界高 lag 假峰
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "span_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "span_linear_independence_final.mp4"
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
