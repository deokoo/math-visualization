#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""邻接矩阵 配乐 ——「WALKFUN-FLydianTrombone」（抒情旋律版）

三要素与库内 66 部旧片均不同：
  - 调性：F 利底亚（F G A B C D E，含 ♯4=B）/ 主旋律 F4=349.23；
          库内 F 调已有大调五声、多利亚、和声小调、对称增音阶，首次用 F 利底亚。
  - 音色：次中音长号连奏（谐波 1..9 + 铜管共振峰 360/980/2150Hz + 5.2Hz
          相位积分颤音 + 滑管 portamento，手写 4 乐句歌唱性旋律）
          + 拉伸泛音谱倾斜垫（C4/E4/G4，微拉伸泛音 [1,2.004,3.013,4.031,5.059]，
          慢速谱重心倾斜 + 三声部不可公度呼吸，无触发点，全新范式）
          + 极轻五度持续低音（C3=130.81，非脉冲）
  - 结构：以本片图 G 的矩阵幂迹 trace(A^k), k=1..12 的对数压缩值生成音符时值，
          487/8 分组重音；全程不循环、持续演进。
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
ROOT = 349.23                     # F4
SCALE = [0, 2, 4, 6, 7, 9, 11]    # F 利底亚（♯4 = B）
SEED = 48707
BEAT = 0.25
GROUP = 487.0 / 8.0 * BEAT

# 本片图 G（五边形 + 弦 1-3）的 trace(A^k), k=1..12
TRACES = np.array([0, 12, 6, 56, 60, 300, 448, 1696, 3048, 9872, 19888, 58544], dtype=float)
WALK_DUR = np.log1p(TRACES)
WALK_DUR = WALK_DUR / WALK_DUR.max()

PHRASES = [
    [0, 2, 3, 4, 3, 2, 1, 0],
    [1, 3, 4, 5, 4, 3, 2, 1],
    [3, 4, 5, 6, 5, 4, 2, 0],
    [2, 3, 2, 1, 2, 4, 3, 0],
]
PAD_ROOTS = [261.63, 329.63, 392.00]   # C4 / E4 / G4（F 利底亚上方的 Cmaj7 色彩）
BASS = 130.81                          # C3


def pitch(deg, octave=0):
    octv, idx = divmod(int(deg), len(SCALE))
    semi = SCALE[idx] + 12 * (octv + octave)
    return ROOT * (2 ** (semi / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, min(n, int(atk * SR)))
    r = max(1, min(n, int(rel * SR)))
    e[:a] = np.linspace(0, 1, a) ** 1.20
    e[-r:] = np.linspace(1, 0, r) ** 1.15
    return e


def trombone(audio, start, freq, dur, amp, slide_from=None):
    """次中音长号连奏：铜管谐波 + 管体共振峰 + 5.2Hz 相位积分颤音 + 滑管。"""
    i0 = int(start * SR)
    n = min(int(dur * SR), len(audio) - i0)
    if n < 200:
        return
    t = np.arange(n) / SR
    f = np.full(n, float(freq))
    if slide_from:
        f = slide_from + (freq - slide_from) * np.exp(-t / 0.11)
    vib = 1.0 + 0.0033 * np.sin(2 * np.pi * 5.2 * t + 0.6) * np.minimum(1.0, t / 0.45)
    phase = 2 * np.pi * np.cumsum(f * vib) / SR
    sig = np.zeros(n)
    for k in range(1, 10):
        hz = k * float(freq)
        form = (1.0 + 0.50 * np.exp(-((hz - 360) / 260) ** 2)
                + 0.38 * np.exp(-((hz - 980) / 420) ** 2)
                + 0.26 * np.exp(-((hz - 2150) / 850) ** 2))
        sig += (form / k ** 1.18) * np.sin(k * phase + 0.07 * k)
    sig /= np.max(np.abs(sig)) + 1e-9
    sig = np.tanh(1.05 * sig) * 0.88
    env = _env(n, 0.085, 0.17)
    audio[i0:i0 + n] += amp * env * sig


def stretched_pad(audio):
    """拉伸泛音谱倾斜垫：微非谐波泛音 + 慢速谱倾斜 + 三声部不可公度呼吸，无触发点。"""
    n = len(audio)
    t = np.arange(n) / SR
    partials = [1.0, 2.004, 3.013, 4.031, 5.059]
    rates = [0.019, 0.026, 0.015]
    amps = [0.044, 0.032, 0.023]
    for v, (base, rate, amp) in enumerate(zip(PAD_ROOTS, rates, amps)):
        f = base * (1.0 + 0.0009 * np.sin(2 * np.pi * (0.031 + 0.005 * v) * t + v))
        phase = 2 * np.pi * np.cumsum(f) / SR
        c = 1.9 + 1.15 * np.sin(2 * np.pi * rate * t + v * 1.41)
        sig = np.zeros(n)
        for h, r in enumerate(partials, start=1):
            w = np.exp(-((h - c) / 1.05) ** 2) / (h ** 0.42)
            sig += w * np.sin(r * phase + 0.33 * h + v * 0.9)
        sig = np.tanh(0.78 * sig / 1.45)
        breath = 0.68 + 0.32 * np.sin(2 * np.pi * (0.037 + 0.008 * v) * t + v * 2.1)
        audio[:] += amp * breath * sig


def soft_fifth(audio):
    """极轻五度持续低音：无触发点、无冲击。"""
    n = len(audio)
    t = np.arange(n) / SR
    f = BASS * (1.0 + 0.0007 * np.sin(2 * np.pi * 0.019 * t))
    phase = 2 * np.pi * np.cumsum(f) / SR
    sig = np.sin(phase) + 0.22 * np.sin(2 * phase + 0.3)
    swell = 0.55 + 0.45 * np.sin(2 * np.pi * 0.024 * t - 0.8) ** 2
    audio[:] += 0.028 * swell * sig


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    n = int(duration * SR)
    audio = np.zeros(n)
    stretched_pad(audio)
    soft_fifth(audio)

    flat = [d for ph in PHRASES for d in ph]
    vals = [0.34 + 0.66 * WALK_DUR[(i * 5 + (i // 8)) % len(WALK_DUR)] for i in range(len(flat))]
    vals = [v * (1.0 + 0.04 * rng.uniform(-1, 1)) for v in vals]
    scale_t = (duration - 0.5) / sum(vals)
    durs = [v * scale_t for v in vals]

    t = 0.28
    k = 0
    for pi, ph in enumerate(PHRASES):
        prev_f = None
        for j, deg in enumerate(ph):
            f = pitch(deg)
            dur = durs[k]
            accent = 1.0 + (0.08 if (k * BEAT) % GROUP < BEAT else 0.0)
            amp = (0.178 + 0.012 * (pi % 2)) * accent
            slide = prev_f if j == 0 else None
            trombone(audio, t, f, dur * 1.13, amp, slide_from=slide)
            prev_f = f
            t += dur
            k += 1
        t += 0.16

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
    print(f"配乐已生成: {path} ({duration:.1f}s, F 利底亚, 长号抒情版)")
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "am_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "adjacency_matrix_final.mp4"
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
