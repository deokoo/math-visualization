#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""函数的连续性与间断点图鉴 配乐 ——「TEAR-FLydianHorn」（抒情旋律版）

三要素与库内旧片均不同：
  - 调性：F 利底亚（F G A B C D E，含特征 ♯4=B）/ 主旋律 F4=349.23；
          库内 F 调此前仅八声音阶、对称增音阶、弗里几亚、多利亚、大调五声，首次 F 利底亚。
  - 音色：柔音圆号连奏（带限谐波 1..12 + 喇叭口共振峰 340/950/2100Hz
          + 柔和弓压起音 + 4.4Hz 相位积分揉弦 + 乐句首 portamento，手写 4 乐句歌唱性旋律）
          + 连续演进「嗯」鼻音合唱暖垫（arcsin 三角型调制器 + 不可公度比 1.618
          + 鼻音共振峰 300/1100/2200Hz，三声部慢漂移、无触发点）
          + 极轻拨弦低音
  - 结构：sqrt(2) 小数位序列 (1,4,1,4,2,1,3,5,6,2,3,7,...) 映射音符时值，
          231/8 分组重音；全程不循环。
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
ROOT = 349.23                       # F4
SCALE = [0, 2, 4, 6, 7, 9, 11]      # F 利底亚（♯4 = B）
SEED = 23107
BEAT = 0.24
GROUP = 231.0 / 8.0 * BEAT

# sqrt(2) = 1.4142135623730950488... 小数位（时值权重，去重后循环取用）
SQRT2_DIGITS = [1, 4, 1, 4, 2, 1, 3, 5, 6, 2, 3, 7, 3, 0, 9, 5, 0, 4, 8, 8, 1, 6, 8, 8, 6, 4, 0, 9, 6, 1, 9, 8]
DUR_MAP = {d: 0.28 + 0.085 * d for d in range(10)}

PHRASES = [
    [0, 1, 2, 3, 4, 3, 2, 1],
    [2, 3, 4, 5, 6, 5, 4, 2],
    [4, 3, 2, 1, 2, 3, 4, 5],
    [6, 5, 4, 3, 2, 1, 0, 0],
]
PAD_ROOTS = [174.61, 261.63, 220.00]  # F3 / C4 / A3
BASS_ROOTS = [174.61, 130.81, 196.00, 174.61]  # F3 / C3 / G3 / F3


def pitch(deg, octave=0):
    octv, idx = divmod(int(deg), len(SCALE))
    semi = SCALE[idx] + 12 * (octv + octave)
    return ROOT * (2 ** (semi / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, min(n, int(atk * SR)))
    r = max(1, min(n, int(rel * SR)))
    e[:a] = np.linspace(0, 1, a) ** 1.25
    e[-r:] = np.linspace(1, 0, r) ** 1.15
    return e


def horn(audio, start, freq, dur, amp, rng, slide_from=None):
    """柔音圆号连奏：温暖歌唱性旋律。"""
    i0 = int(start * SR)
    n = min(int(dur * SR), len(audio) - i0)
    if n < 200:
        return
    t = np.arange(n) / SR
    f = np.full(n, float(freq))
    if slide_from:
        f = slide_from + (freq - slide_from) * np.exp(-t / 0.075)
    vib = 1.0 + 0.0036 * np.sin(2 * np.pi * 4.4 * t) * np.minimum(1.0, t / 0.40)
    phase = 2 * np.pi * np.cumsum(f * vib) / SR
    sig = np.zeros(n)
    for k in range(1, 13):
        sig += (1.0 / k ** 1.30) * np.sin(k * phase + 0.09 * k)
    # 喇叭口共振峰频域加权（340 / 950 / 2100Hz）
    spec = np.fft.rfft(sig)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    bell = (1.0 + 0.72 * np.exp(-((freqs - 340) / 150) ** 2)
            + 0.48 * np.exp(-((freqs - 950) / 260) ** 2)
            + 0.26 * np.exp(-((freqs - 2100) / 520) ** 2))
    sig = np.fft.irfft(spec * bell, n=n)
    sig /= np.max(np.abs(sig)) + 1e-9
    air = rng.normal(0, 1, n)
    air = np.convolve(air, np.ones(28) / 28, mode="same")
    sig += 0.012 * air
    env = _env(n, 0.12, 0.18)
    audio[i0:i0 + n] += amp * env * sig


def nasal_pad(audio):
    """连续演进「嗯」鼻音合唱暖垫：arcsin 三角型调制器，无触发点。"""
    n = len(audio)
    t = np.arange(n) / SR
    rates = [0.031, 0.047, 0.067]
    amps = [0.050, 0.038, 0.028]
    for voice, (base, rate, amp) in enumerate(zip(PAD_ROOTS, rates, amps)):
        f = base * (1.0 + 0.0019 * np.sin(2 * np.pi * rate * t + voice * 1.4))
        phase = 2 * np.pi * np.cumsum(f) / SR
        # arcsin 三角型调制（非正弦、非 tanh 折叠），不可公度比 1.618
        mod = 0.58 * np.arcsin(np.sin(1.618 * phase + voice * 1.1))
        sig = np.sin(phase + mod)
        # 鼻音共振峰 300 / 1100 / 2200Hz 非整数谐波染色
        sig += 0.24 * np.sin(2.83 * phase + 0.5 * voice)
        sig += 0.13 * np.sin(5.21 * phase + 1.0 * voice)
        sig += 0.06 * np.sin(10.37 * phase + 1.6 * voice)
        sig = np.tanh(1.18 * sig)
        sig /= np.max(np.abs(sig)) + 1e-9
        breath = 0.74 + 0.26 * np.sin(2 * np.pi * (0.037 + 0.011 * voice) * t + voice)
        audio[:] += amp * 0.76 * breath * sig


def pluck_bass(audio, start, freq, amp):
    i0 = int(start * SR)
    n = min(int(1.20 * SR), len(audio) - i0)
    if n < 200:
        return
    t = np.arange(n) / SR
    sig = (2 / np.pi) * np.arcsin(np.sin(2 * np.pi * freq * t))
    sig += 0.15 * np.sin(4 * np.pi * freq * t + 0.3)
    env = np.exp(-t / 0.46) * np.minimum(1.0, t / 0.014)
    audio[i0:i0 + n] += amp * env * sig


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    n = int(duration * SR)
    audio = np.zeros(n)
    nasal_pad(audio)

    flat = [d for ph in PHRASES for d in ph]
    raw = [DUR_MAP[SQRT2_DIGITS[(i * 3 + i // 8) % len(SQRT2_DIGITS)]] for i in range(len(flat))]
    scale_t = (duration - 0.7) / sum(raw)
    durs = [d * scale_t for d in raw]

    t = 0.35
    k = 0
    for pi, ph in enumerate(PHRASES):
        pluck_bass(audio, t, BASS_ROOTS[pi], 0.080)
        prev_f = None
        for j, deg in enumerate(ph):
            f = pitch(deg, octave=0)
            dur = durs[k]
            accent = 1.0 + (0.09 if (k * BEAT) % GROUP < BEAT else 0.0)
            amp = (0.16 + 0.016 * (pi % 2)) * accent
            slide = prev_f if j == 0 else None
            horn(audio, t, f, dur * 1.12, amp, rng, slide_from=slide)
            prev_f = f
            t += dur
            k += 1
        t += 0.22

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
    print(f"配乐已生成: {path} ({duration:.1f}s, F 利底亚, 柔音圆号抒情版)")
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "cd_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "continuity_discontinuity_final.mp4"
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
