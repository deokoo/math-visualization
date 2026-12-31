#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""二项式定理 配乐 ——「PASCAL-FSharpLydianHummingVoice」（抒情旋律版）

三要素与库内旧片均不同：
  - 调性：F♯ 利底亚（F♯ G♯ A♯ B♯ C♯ D♯ E♯，特征增四度 B♯=C）/ 主旋律 F♯4=369.99
          库内 F♯ 仅有大调、多利亚、弗里几亚，首次用 F♯ 利底亚。
  - 音色：无词哼鸣人声连奏（正弦主导 + 300/900/2400Hz 三共振峰柔和加权 + 4.8Hz 相位积分颤音
          + 乐句滑音 portamento + 轻气息噪声，手写 4 乐句歌唱性旋律）
          + 全通相位扩散簧片垫（4 声部带限簧片泛音经三级全通相位扩散器 FFT 滤波，
          不可公度慢漂移、无触发点、连续演进，全新范式）
          + 柔和三角波低音持续（无拨奏）
  - 结构：杨辉三角每行奇数项个数序列（Lucas 定理 2^popcount(n)，呼应二项式定理主题）
          对数压缩驱动音符时值与加花，607/8 分组重音；全程不循环。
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
ROOT = 369.99                       # F#4
SCALE = [0, 2, 4, 6, 7, 9, 11]      # F# 利底亚（第 4 级升半音 = B#）
SEED = 60707
BEAT = 0.25
GROUP = 607.0 / 8.0 * BEAT

# 杨辉三角第 0..8 行奇数项个数（Lucas 定理 2^popcount(n)）
PASCAL_ODD = [1, 2, 2, 4, 2, 4, 4, 8, 2, 4, 4, 8, 4, 8, 8, 16]
DUR_MAP = {k: 0.34 + 0.046 * ((k * 7) % 13) for k in PASCAL_ODD}

# 手写 4 乐句歌唱性旋律（F# 利底亚音级，级进为主，突出增四度音级 3）
PHRASES = [
    [0, 2, 3, 4, 3, 2, 1, 0],
    [2, 3, 4, 5, 6, 5, 4, 3],
    [4, 5, 6, 7, 8, 7, 6, 4],
    [5, 4, 3, 2, 1, 2, 0, 0],
]
PAD_FREQS = [185.00, 277.18, 369.99, 554.37]   # F#3 C#4 F#4 C#5
BASS_FREQ = 92.50                                # F#2


def pitch(deg, octave=0):
    """浮点度数支持（连续演进滑移）与整数度数。"""
    if np.ndim(deg) == 0:
        d = int(deg)
        octv, idx = divmod(d, len(SCALE))
        semi = SCALE[idx] + 12 * (octv + octave - 1)
        return ROOT * (2 ** (semi / 12.0))
    arr = np.asarray(deg, dtype=float)
    octv = np.floor(arr / len(SCALE))
    idx = np.mod(arr, len(SCALE)).astype(int)
    semi = np.array([SCALE[i] for i in idx.flat], dtype=float).reshape(arr.shape) + 12 * (octv + octave - 1)
    return ROOT * (2 ** (semi / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, min(n, int(atk * SR)))
    r = max(1, min(n, int(rel * SR)))
    e[:a] = np.linspace(0, 1, a) ** 1.5
    e[-r:] = np.linspace(1, 0, r) ** 1.4
    return e


def humming_voice(audio, start, freq, dur, amp, rng, prev_freq=None, phrase_pos=0):
    """无词哼鸣人声连奏：三共振峰柔和加权 + 4.8Hz 颤音 + 滑音 + 轻气息。"""
    i0 = int(start * SR)
    n = min(int(dur * SR), len(audio) - i0)
    if n < 200:
        return
    t = np.arange(n) / SR
    glide = np.ones(n)
    if prev_freq is not None and prev_freq > 0:
        glide = 1.0 + (prev_freq / freq - 1.0) * np.exp(-t / 0.055)
    vib_depth = 0.0028 + 0.0009 * min(1.0, start / 18.0)
    vib = vib_depth * np.sin(2 * np.pi * 4.8 * t + 0.5 + phrase_pos * 0.4) * np.minimum(1.0, t / 0.30)
    phase = 2 * np.pi * np.cumsum(freq * glide * (1.0 + vib)) / SR
    # 哼鸣「mmm」共鸣：基频主导 + 三处柔和共振峰增益
    sig = np.sin(phase)
    for h, gain in ((2, 0.24), (3, 0.11), (4, 0.055), (5, 0.028)):
        fh = freq * h
        formant = (0.55 * np.exp(-0.5 * ((fh - 300.0) / 210.0) ** 2)
                   + 0.45 * np.exp(-0.5 * ((fh - 900.0) / 420.0) ** 2)
                   + 0.18 * np.exp(-0.5 * ((fh - 2400.0) / 800.0) ** 2))
        sig += gain * (0.45 + formant) * np.sin(h * phase + 0.18 * h)
    # 极轻气息噪声（低通 1600Hz 近似：滑动均值）
    wn = rng.standard_normal(n)
    k = 24
    breath = np.convolve(wn, np.ones(k) / k, mode="same")
    sig += 0.018 * breath
    env = _env(n, 0.055, 0.28) * (0.90 + 0.10 * np.sin(2 * np.pi * 0.31 * t + phrase_pos))
    audio[i0:i0 + n] += amp * env * sig


def _allpass_fft(sig, coeff, ap_harmonics):
    """一阶全通相位扩散器（频域单位模滤波，改变相位不改变幅度谱）。"""
    spec = np.fft.rfft(sig)
    w = 2 * np.pi * np.fft.rfftfreq(len(sig), 1.0 / SR)
    z = np.exp(-1j * w)
    H = (coeff - z) / (1.0 - coeff * z)
    for _ in range(ap_harmonics):
        H *= H
    return np.fft.irfft(spec * H, n=len(sig))


def reed_allpass_pad(audio, duration, rng):
    """全通相位扩散簧片垫：4 声部带限簧片泛音 + 三级全通相位扩散，无触发点。"""
    n = len(audio)
    t = np.arange(n) / SR
    total = np.zeros(n)
    ap_coeffs = [0.62, 0.47, 0.71]
    for j, f0 in enumerate(PAD_FREQS):
        rate = 0.013 + 0.0041 * j
        drift = 0.0014 * np.sin(2 * np.pi * rate * t + j * 1.17)
        ph = 2 * np.pi * np.cumsum(f0 * (1.0 + drift)) / SR
        # 带限簧片泛音（奇次稍强，非纯正弦）
        voice = np.zeros(n)
        for h in range(1, 6):
            voice += (0.85 / (h ** 1.35)) * np.sin(h * ph + 0.3 * j + 0.2 * h)
        voice = _allpass_fft(voice, ap_coeffs[j % 3], 1)
        breath = 0.52 + 0.48 * np.sin(2 * np.pi * (0.009 + 0.0027 * j) * t + j * 1.41) ** 2
        total += (0.085 / (1 + 0.20 * j)) * breath * voice
    fade_in = np.minimum(1.0, 0.25 + 0.75 * t / 9.0)
    audio[:] += 0.115 * total * fade_in


def soft_triangle_bass(audio, duration):
    """柔和三角低音持续：无拨奏、慢速低通与呼吸。"""
    n = len(audio)
    t = np.arange(n) / SR
    drift = 0.0009 * np.sin(2 * np.pi * 0.012 * t)
    ph = 2 * np.pi * np.cumsum(BASS_FREQ * (1.0 + drift)) / SR
    tri = (2 / np.pi) * np.arcsin(np.sin(ph))
    swell = 0.70 + 0.30 * np.sin(2 * np.pi * 0.021 * t + 0.8) ** 2
    audio[:] += 0.048 * tri * swell * np.minimum(1.0, 0.20 + 0.80 * t / 6.0)


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    n = int(duration * SR)
    audio = np.zeros(n)
    reed_allpass_pad(audio, duration, rng)
    soft_triangle_bass(audio, duration)

    flat = [d for ph in PHRASES for d in ph]
    raw = [DUR_MAP[PASCAL_ODD[(i + (i // 8) * 3) % len(PASCAL_ODD)]] for i in range(len(flat))]
    scale_t = (duration - 0.9) / sum(raw)
    durs = [d * scale_t for d in raw]

    t = 0.32
    k = 0
    prev = None
    for pi, ph in enumerate(PHRASES):
        for j, deg in enumerate(ph):
            c = PASCAL_ODD[(k + pi * 2) % len(PASCAL_ODD)]
            micro = 0 if c <= 2 else (1 if c <= 4 else -1)
            d_use = max(0, min(8, deg + micro))
            f = pitch(d_use)
            dur = durs[k]
            accent = 1.0 + (0.07 if (k * BEAT) % GROUP < BEAT else 0.0)
            amp = (0.165 + 0.012 * (pi % 2)) * accent
            humming_voice(audio, t, f, dur * 1.28, amp, rng, prev_freq=prev, phrase_pos=k)
            prev = f
            t += dur
            k += 1
        t += 0.26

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
    print(f"配乐已生成: {path} ({duration:.1f}s, F# 利底亚, 哼鸣人声抒情版)")
    print(f"  音符数 {k}，乐句数 {len(PHRASES)}")


def discover_old_bgms():
    self_sha = hashlib.sha256(BGM.read_bytes()).hexdigest() if BGM.exists() else ""
    found = set()
    for pat in ("*/bgm*.wav", "*/*bgm*.wav", "*/*/*bgm*.wav", "*/*/*/*bgm*.wav"):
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
    xx = _load_mono(path, seconds=22)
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
    print(f"  自身自相关峰（低通4k+step8，跳过 <0.4s）: {peak:.3f} "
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "bt_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "binomial_theorem_final.mp4"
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
    print("输出成片:", dst, dst.stat().st_size)


if __name__ == "__main__":
    main()
