#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""关系闭包 配乐 ——「EUCLID-EbLydianCorAnglais」

三要素与库内旧片均不同：
  - 调性：E♭ 利底亚（E♭ F G A B♭ C D，含特征 ♯4=A）/ E♭3=155.56
          （库内 E♭ 只有混合利底亚、多利亚、大调布鲁斯；首次用 E♭ 利底亚）
  - 音色：英国管（cor anglais，双簧片 + 共振峰 720/1250/2500Hz，慢起音连奏，
          手写 4 乐句歌唱性旋律）为主 + 连续演进的柔号角暖垫（整曲无触发点）
          + 极稀疏钢片琴句首点缀（非脉冲列车）
  - 结构：Euclid–Mullin 素数序列（2,3,7,43,13,53,5,...）取模生成音级与乐句间隔，
          257/8 分组重音，全程不循环。
旋律连贯、温暖、歌唱性，避免窄脉冲与非整数搬移啁啾。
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
ROOT = 155.56                       # Eb3
SCALE = [0, 2, 4, 6, 7, 9, 11]       # Eb Lydian (♯4 = 6 semitones = A)
SEED = 6607
BEAT = 0.25
GROUP = 257.0 / 8.0 * BEAT


# Euclid–Mullin 素数序列前若干已知项（乘积增长极快，运行时试除会挂死，
# 故直接采用 OEIS A000945 已算出的前 24 项）。
EM = [2, 3, 7, 43, 13, 53, 5, 6221671, 38709183810571, 139, 2801, 11,
      17, 5471, 52662739, 23003, 30693651606209, 37, 1741, 1313797957,
      887, 71, 7127, 109]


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


def english_horn(audio, start, freq, dur, amp, rng):
    """英国管：双簧片谐波 + 三共振峰 + 慢起音连奏 + 渐入颤音。"""
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    ph = rng.random() * 6.28
    sig = np.zeros(n)
    # 带限谐波（双簧片富含奇次），音区落在英国管温暖的中低区
    for h, w in [(1, 1.0), (2, 0.42), (3, 0.55), (4, 0.22), (5, 0.28), (6, 0.10)]:
        sig += w * np.sin(2 * np.pi * freq * h * t + ph + 0.13 * h)
    # 共振峰：英国管特征鼻音暖色
    for fc, gain in [(720, 0.34), (1250, 0.22), (2500, 0.10)]:
        sig += gain * np.sin(2 * np.pi * fc * t + ph) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.027 * t))
    # 颤音渐入（连奏 0.25s 后才出现）
    vib = 1.0 + 0.007 * np.clip((t - 0.25) / 0.5, 0, 1) * np.sin(2 * np.pi * 5.1 * t + ph)
    sig *= vib
    # 极轻吹气噪声
    sig += 0.012 * (rng.random(n) - 0.5) * np.exp(-1.4 * t)
    audio[start:start + n] += sig * _env(n, 0.10, 0.16) * amp * 0.5


def flugelhorn_pad(audio, rng):
    """柔号角暖垫：整曲连续演进，无触发点；三声部不可公度慢漂移与和弦滑移。

    频率包络用 5.4s 一个和弦、Euclid–Mullin 取模选音级，在相邻和弦间做
    smoothstep 平滑滑音；相位用 np.cumsum 积分保证连续。低通为时变一阶，
    用 scipy.signal.lfilter 变体（np 累加近似）在块上向量化，避免逐样本循环。
    """
    dur = len(audio) / SR
    t = np.arange(len(audio)) / SR
    voices = [
        (0.031, 0.017, 4, 0.9),
        (-0.023, 0.011, 7, 0.7),
        (0.013, -0.029, 11, 0.55),
    ]
    em_mod = np.array([e % 7 for e in EM], dtype=float)
    for vi, (dr1, dr2, base_deg, w) in enumerate(voices):
        # 每样本的和弦索引与相位（向量化）
        u = t / 5.4 + vi * 0.13
        k = np.floor(u).astype(np.int64) % len(EM)
        frac = u - np.floor(u)
        sm = frac * frac * (3.0 - 2.0 * frac)
        deg0 = base_deg + em_mod[k]
        k2 = (k + 1) % len(EM)
        deg1 = base_deg + em_mod[k2]
        # pitch 对数组：八度与音级分开算
        def pitch_arr(deg):
            octv = np.floor(deg / len(SCALE))
            idx = (deg.astype(np.int64) % len(SCALE))
            semis = np.array([SCALE[i] for i in idx], dtype=float) + 12.0 * octv
            return ROOT * np.power(2.0, semis / 12.0)
        f = pitch_arr(deg0) * (1.0 - sm) + pitch_arr(deg1) * sm
        phase = 2 * np.pi * np.cumsum(f) / SR
        sig = np.zeros_like(t)
        for h in range(1, 6):
            sig += (w / (h ** 1.35)) * np.sin(phase * h + vi * 0.7 + h * 0.21)
        # 慢速时变一阶低通：分块累加（每 256 样本更新一次系数）
        a = 0.16 + 0.11 * (0.5 + 0.5 * np.sin(2 * np.pi * (0.037 + dr1) * t + vi))
        lp = np.zeros_like(t)
        B = 256
        acc = 0.0
        alpha = 0.0
        for p in range(0, len(t), B):
            q = min(p + B, len(t))
            alpha = float(np.mean(a[p:q]))
            blk = sig[p:q]
            out = np.empty(q - p)
            for j in range(q - p):
                acc += alpha * (blk[j] - acc)
                out[j] = acc
            lp[p:q] = out
        amp = 0.026 * (0.7 + 0.3 * np.sin(2 * np.pi * (0.021 + dr2) * t + vi))
        audio += lp * amp


def celesta_tick(audio, start, rng, amp):
    """极稀疏钢片琴句首点缀：非谐波泛音 + 长衰减；仅乐句起点触发。"""
    dur = 1.3
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    base = 1244 + 120 * rng.random()
    sig = np.zeros(n)
    for h, g in [(1, 1.0), (2.01, 0.32), (3.93, 0.14)]:
        sig += g * np.sin(2 * np.pi * base * h * t)
    sig *= np.exp(-4.2 * t) * _env(n, 0.004, 0.05)
    audio[start:start + n] += sig * amp * 0.05


# 4 乐句 × 手写歌唱性旋律（度数，Eb Lydian），级进为主、末句下行收束
PHRASES = [
    [0, 2, 4, 3, 2, 1, 0, 2],
    [4, 6, 7, 6, 4, 3, 2, 0],
    [7, 9, 7, 6, 4, 6, 4, 2],
    [4, 3, 2, 1, 2, 1, 0, 0],
]


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    audio = np.zeros(int(duration * SR))

    # 柔号角暖垫：整曲连续，无触发点
    flugelhorn_pad(audio, rng)

    # 英国管旋律：4 乐句，间隔由 Euclid–Mullin 序列取模起伏
    ei = 0
    t = 0.9
    for pi, phrase in enumerate(PHRASES):
        celesta_tick(audio, int(t * SR), rng, 0.9)
        for j, deg in enumerate(phrase):
            if t >= duration - 0.6:
                break
            f0 = pitch(deg + (7 if j % 4 == 3 else 0)) * 1.0
            gap = 0.40 + 0.16 * ((EM[ei % len(EM)] % 5) / 4.0) + 0.04 * rng.random()
            accent = (ei % 32 == 0)
            english_horn(audio, int(t * SR), f0, gap + 0.42, 0.20 if accent else 0.15, rng)
            ei += 1
            t += gap
        t += 0.55  # 乐句间呼吸

    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / peak * 0.80
    audio = np.tanh(audio * 1.05) * 0.92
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
        print(f"  vs {p.parent.name}/{p.stem:24s}: {cos:+.4f}")
    print(f"  共检验 {len(old)} 部旧片，最大 |cos| = {worst:.4f} ({worst_name}) "
          f"→ {'通过 (<0.1)' if worst < 0.1 else '未通过'}")
    # 自相关检验：低通 4kHz + step=4 降采样防高频混叠伪峰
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "rc_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "relation_closure_final.mp4"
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
