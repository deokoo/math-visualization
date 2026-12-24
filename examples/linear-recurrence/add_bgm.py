#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""线性递推关系 配乐 ——「FIBONACCI-DMajorFlugelhorn」

三要素与库内旧片均不同：
  - 调性：D 自然大调（D E F# G A B C#）/ 主音 D4=293.66（库内 D 调首次自然大调；
          此前仅 D 小调五声 / D 半音阶 / D 多利亚 / D 对称减音阶 / D 弗里几亚）
  - 音色：柔音小号 flugelhorn 连奏（圆锥铜管柔和谐波 1..8 + 500/1200/2600Hz 管体共振峰
          + 极轻气息 + 4.8Hz 相位积分颤音 + portamento，手写 4 乐句歌唱性旋律）
          + 噪声激励三模态共振管风琴暖垫（时变 SVF 带通，无触发点、连续演进）
          + 极轻拨弦低音
  - 结构：斐波那契数 1,1,2,3,5,8,13,21 经对数压缩驱动音符时值与乐句重音
          （呼应线性递推主题），311/8 分组；全程不循环、持续演进
用法：python add_bgm.py [silent.mp4] [final.mp4]
"""
import hashlib
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt, lfilter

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
ROOT_F = 293.66                    # D4
SCALE = [0, 2, 4, 5, 7, 9, 11]     # D 自然大调
SEED = 31217
BEAT = 0.30
GROUP = 311.0 / 8.0                # 38.875 音符分组重音

FIB8 = [1, 1, 2, 3, 5, 8, 13, 21]


def pitch(deg, octave=0):
    """支持标量或数组度数（浮点度数插值半音）。"""
    d = np.asarray(deg, dtype=np.float64)
    base = np.floor(d).astype(np.int64)
    frac = d - base
    octv, idx = np.divmod(base, len(SCALE))
    s0 = np.array([SCALE[i % len(SCALE)] for i in idx.ravel()], dtype=np.float64).reshape(idx.shape)
    s1 = np.array([SCALE[(i + 1) % len(SCALE)] for i in idx.ravel()], dtype=np.float64).reshape(idx.shape)
    semi = s0 + frac * (s1 - s0) + 12.0 * (octv + octave)
    return ROOT_F * np.power(2.0, semi / 12.0)


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, min(n, int(atk * SR)))
    r = max(1, min(n, int(rel * SR)))
    e[:a] = np.linspace(0, 1, a)
    e[-r:] = np.linspace(1, 0, r)
    return e


def flugelhorn(audio, start, freq, dur, amp, rng):
    """柔音小号连奏：圆锥铜管柔和频谱 + 管体共振峰 + 气息 + 相位积分颤音 + portamento。"""
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    # 起音 45ms 内从低一个全音滑入目标音（相位积分，避免啁啾感）
    glide = np.where(t < 0.045, 0.12 * (1.0 - t / 0.045) ** 2, 0.0)
    vib = 1.0 + 0.0026 * np.sin(2 * np.pi * 4.8 * t + 0.7)
    inst_f = freq * (1.0 - glide) * vib
    ph = 2 * np.pi * np.cumsum(inst_f) / SR
    # 圆锥铜管谐波权重
    hw = np.array([1.0, 0.62, 0.44, 0.28, 0.18, 0.11, 0.07, 0.04])
    # 管体共振峰（柔和钟形加权）
    sig = np.zeros(n)
    for h, g in enumerate(hw, start=1):
        hf = freq * h
        form = (0.55 + 0.45 * np.exp(-((hf - 500) / 420) ** 2)
                + 0.30 * np.exp(-((hf - 1200) / 700) ** 2)
                + 0.18 * np.exp(-((hf - 2600) / 1100) ** 2))
        sig += g * form * np.sin(h * ph + 0.21 * h)
    # 极轻气息噪声（低通后随包络）
    noise = rng.standard_normal(n)
    breath = sosfilt(butter(2, 1600, btype="low", fs=SR, output="sos"), noise)
    env = _env(n, 0.055, 0.20) * np.exp(-0.32 * t)
    audio[start:start + n] += (sig * 0.24 + breath * 0.006) * env * amp


def resonance_pad(audio, seg, dur, freqs, amp, rng):
    """噪声激励三模态共振管风琴暖垫：时变二阶带通，无触发点、连续演进。"""
    start = int(seg * SR)
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    noise = rng.standard_normal(n)
    out = np.zeros(n)
    blksz = 4096
    for f0 in freqs:
        sig = np.zeros(n)
        for b0 in range(0, n, blksz):
            b1 = min(n, b0 + blksz)
            # 模态中心在块间缓慢漂移（不可公度速率，避免周期）
            tt = (b0 + b1) * 0.5 / SR + seg
            fc = f0 * (1.0 + 0.0025 * np.sin(2 * np.pi * 0.073 * tt)
                       + 0.0017 * np.sin(2 * np.pi * 0.041 * tt))
            w0 = 2 * np.pi * fc / SR
            alpha = np.sin(w0) / (2 * 7.5)
            ba = np.array([alpha, 0.0, -alpha]) / (1 + alpha)
            aa = np.array([1.0, -2 * np.cos(w0), 1 - alpha]) / (1 + alpha)
            # 激励 = 低幅噪声 + 极柔同频正弦（赋予和声骨架）
            tb = np.arange(b0, b1) / SR
            exc = 0.45 * noise[b0:b1] + 0.55 * np.sin(2 * np.pi * fc * tb)
            sig[b0:b1] = lfilter(ba, aa, exc)
        out += sig
    out = out / (len(freqs) ** 0.6)
    audio[start:start + n] += out * _env(n, 1.4, 2.2) * amp


def pizz_bass(audio, start, freq, amp):
    """极轻拨弦低音：每乐句一次，温暖不抢主旋律。"""
    dur = 1.4
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    sig = np.sin(2 * np.pi * freq * t) + 0.22 * np.sin(2 * np.pi * freq * 2 * t)
    audio[start:start + n] += sig * np.exp(-3.0 * t) * amp * 0.045


# 手写 4 乐句 D 大调歌唱性旋律（级进为主，抒情连贯）
PHRASES = [
    [0, 2, 4, 5, 4, 2, 0, 2, 4, 2],
    [4, 5, 7, 9, 7, 5, 4, 2, 4, 0],
    [7, 9, 11, 9, 7, 5, 4, 5, 7, 5],
    [4, 2, 0, 2, 4, 5, 4, 2, 0, 0],
]


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    audio = np.zeros(int(duration * SR))

    # 暖垫：连续演进的三模态和声床，每 7.5~9s 移一个和声中心（无触发点）
    chord_degrees = [0, 4, 5, 2, 7, 4, 0, 5, 9, 4, 0]
    cursor = 0.0
    ci = 0
    while cursor < duration:
        cd = chord_degrees[ci % len(chord_degrees)]
        base = pitch(cd, octave=0) / 2.0        # D3 附近
        freqs = [base * 1.0, base * 1.5, base * 2.0]
        dur = 7.6 + 1.4 * (FIB8[ci % 8] / 21.0)
        resonance_pad(audio, cursor, dur, freqs, 0.085, rng)
        cursor += dur * 0.68
        ci += 1

    # 主旋律：4 乐句持续变奏，随循环次数上移/展开，绝不精确重复
    t = 0.85
    k = 0
    cycle = 0
    while t < duration - 0.7:
        phrase = PHRASES[(cycle + k // 10) % len(PHRASES)]
        for j, deg in enumerate(phrase):
            if t >= duration - 0.5:
                break
            # 随周期缓慢抬升/回落，加入非整数微扰使乐句常新
            fdeg = deg + (0.35 if cycle % 2 == 1 else 0.0) + 0.12 * np.sin(0.37 * k)
            f0 = pitch(fdeg, octave=1)
            fb = FIB8[k % 8]
            gap = BEAT + 0.065 * np.log2(float(fb))
            gap *= 1.0 + 0.018 * np.sin(0.53 * k + cycle)
            accent = (k % int(GROUP) == 0)
            amp = 0.24 if accent else (0.185 + 0.02 * np.sin(0.41 * k))
            flugelhorn(audio, int(t * SR), f0, min(1.05, gap * 2.2), amp, rng)
            k += 1
            t += gap
        if t < duration - 0.5:
            bass_deg = phrase[0] + chord_degrees[cycle % len(chord_degrees)] * 0.0
            pizz_bass(audio, int(t * SR), pitch(bass_deg, octave=0) / 2.0, 1.0)
        t += 0.42 + 0.06 * np.sin(cycle * 0.9)
        cycle += 1

    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / peak * 0.80
    audio = np.tanh(audio * 1.01) * 0.92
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
    lp = sosfilt(butter(2, 4000, btype="low", fs=SR, output="sos"), xx)
    z = lp[::4]
    z = z - z.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[:len(z)]
    ac /= ac[0] + 1e-12
    lo, hi = int(0.4 * SR / 4), len(ac) // 2
    peak = float(np.max(ac[lo:hi]))
    print(f"  自身自相关峰（跳过 <0.4s，4kHz 低通 + step=4）: {peak:.3f} "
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "lr_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "linear_recurrence_final.mp4"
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
    print(f"完成: {dst} ({dst.stat().st_size / 1024 / 1024:.2f} MB)")


if __name__ == "__main__":
    main()
