#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""树与生成树 配乐 ——「CALKIN-EMixolydianClarinet」（抒情旋律版）

三要素与库内旧片均不同：
  - 调性：E 混合利底亚（E F# G# A B C# D，特征降七度 D）/ 主旋律 E4=329.63
          库内 E 调已用小调五声、大调、弗里几亚、利底亚，首次用混合利底亚。
  - 音色：单簧管连奏（奇次谐波主导 1,3,5,7,9 + 管体共振峰 700/1500/2800Hz
          + 柔和气息 + 4.6Hz 相位积分颤音 + 乐句首 portamento，手写 4 乐句歌唱性旋律）
          + 亚谐波 FM 暖垫（载波 f0，调制器 f0/2.399 低于载波，慢速演进调制指数，
          无触发点、连续演进）+ 极轻拨弦低音（每乐句一次）
  - 结构：Calkin–Wilf 有理数树广度序列（分子+分母）驱动音符时值与音级微扰，
          349/8 分组重音；呼应「树」主题，全程不循环。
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
ROOT = 329.63                       # E4
SCALE = [0, 2, 4, 5, 7, 9, 10]      # E 混合利底亚
SEED = 34907
BEAT = 0.25
GROUP = 349.0 / 8.0 * BEAT

# Calkin–Wilf 树广度优先的有理数序列：1/1, 1/2, 2/1, 1/3, 3/2, 2/3, 3/1, ...
def calkin_wilf(n):
    q = [(1, 1)]
    out = []
    while len(out) < n:
        a, b = q.pop(0)
        out.append((a, b))
        q.append((a, a + b))
        q.append((a + b, b))
    return out


CW = calkin_wilf(64)
CW_VAL = [a + b for a, b in CW]
DUR_MAP = {v: 0.30 + 0.055 * min(v, 10) for v in sorted(set(CW_VAL))}

PHRASES = [
    [0, 2, 3, 4, 5, 4, 3, 2],
    [2, 3, 4, 2, 1, 0, 2, 4],
    [4, 5, 7, 6, 5, 4, 3, 2],
    [3, 2, 1, 0, 2, 1, 0, 0],
]
PAD_ROOTS = [164.81, 207.65, 246.94]   # E3 / G#3 / B3
BASS_ROOTS = [82.41, 110.00, 123.47, 82.41]  # E2 / A2 / B2 / E2


def pitch(deg, octave=0):
    octv, idx = divmod(int(deg), len(SCALE))
    semi = SCALE[idx] + 12 * (octv + octave)
    return ROOT * (2 ** (semi / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, min(n, int(atk * SR)))
    r = max(1, min(n, int(rel * SR)))
    e[:a] = np.linspace(0, 1, a) ** 1.3
    e[-r:] = np.linspace(1, 0, r) ** 1.25
    return e


def clarinet(audio, start, freq, dur, amp, rng, slide_from=None):
    """单簧管连奏：奇次谐波主导 + 管体共振峰 + 柔和气息 + 相位积分颤音。"""
    i0 = int(start * SR)
    n = min(int(dur * SR), len(audio) - i0)
    if n < 200:
        return
    t = np.arange(n) / SR
    f = np.full(n, float(freq))
    if slide_from:
        f = slide_from + (freq - slide_from) * np.exp(-t / 0.075)
    vib = 1.0 + 0.0038 * np.sin(2 * np.pi * 4.6 * t) * np.minimum(1.0, t / 0.38)
    phase = 2 * np.pi * np.cumsum(f * vib) / SR
    weights = {1: 1.00, 2: 0.07, 3: 0.56, 4: 0.04, 5: 0.25, 6: 0.02, 7: 0.12, 9: 0.05}
    sig = np.zeros(n)
    for k, w in weights.items():
        sig += w * np.sin(k * phase + 0.07 * k)
    # 管体三共振峰（700 / 1500 / 2800Hz）
    spec = np.fft.rfft(sig)
    freqs = np.fft.rfftfreq(n, 1.0 / SR)
    body = (1.0 + 0.75 * np.exp(-((freqs - 700) / 280) ** 2)
            + 0.50 * np.exp(-((freqs - 1500) / 420) ** 2)
            + 0.30 * np.exp(-((freqs - 2800) / 650) ** 2))
    sig = np.fft.irfft(spec * body, n=n)
    sig /= np.max(np.abs(sig)) + 1e-9
    air = rng.normal(0, 1, n)
    air = np.convolve(air, np.ones(18) / 18, mode="same")
    sig += 0.014 * air
    env = _env(n, 0.085, 0.17)
    audio[i0:i0 + n] += amp * env * sig


def subharmonic_fm_pad(audio, duration):
    """连续演进的亚谐波 FM 暖垫：调制器频率低于载波 f0/2.399，无触发点。"""
    n = len(audio)
    t = np.arange(n) / SR
    rates = [0.029, 0.043, 0.061]
    amps = [0.058, 0.043, 0.032]
    ratio = 1.0 / 2.399          # 亚谐波调制器（低于载波）
    for voice, (base, rate, amp) in enumerate(zip(PAD_ROOTS, rates, amps)):
        f = base * (1.0 + 0.0018 * np.sin(2 * np.pi * rate * t + voice * 1.4))
        phase = 2 * np.pi * np.cumsum(f) / SR
        mod_phase = ratio * phase + voice * 0.9
        # 非正弦调制器 tanh(sin) + 慢速演进的调制指数
        mod_idx = 1.15 + 0.95 * (0.5 + 0.5 * np.sin(2 * np.pi * (0.023 + 0.008 * voice) * t))
        mod = mod_idx * np.tanh(1.5 * np.sin(mod_phase))
        sig = np.sin(phase + mod)
        sig += 0.11 * np.sin(2.0 * phase + 0.3 * voice)
        sig = np.tanh(1.15 * sig)
        sig /= np.max(np.abs(sig)) + 1e-9
        breath = 0.76 + 0.24 * np.sin(2 * np.pi * (0.035 + 0.011 * voice) * t + voice * 1.1)
        audio[:] += amp * breath * sig


def pluck_bass(audio, start, freq, amp):
    i0 = int(start * SR)
    n = min(int(1.2 * SR), len(audio) - i0)
    if n < 200:
        return
    t = np.arange(n) / SR
    sig = (2 / np.pi) * np.arcsin(np.sin(2 * np.pi * freq * t))
    sig += 0.14 * np.sin(4 * np.pi * freq * t + 0.35)
    env = np.exp(-t / 0.45) * np.minimum(1.0, t / 0.014)
    audio[i0:i0 + n] += amp * env * sig


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    n = int(duration * SR)
    audio = np.zeros(n)
    subharmonic_fm_pad(audio, duration)

    flat = [d for ph in PHRASES for d in ph]
    cw_idx = [CW_VAL[(i + (i // 8)) % len(CW_VAL)] for i in range(len(flat))]
    raw = [DUR_MAP[v] for v in cw_idx]
    scale_t = (duration - 0.7) / sum(raw)
    durs = [d * scale_t for d in raw]

    t = 0.35
    k = 0
    for pi, ph in enumerate(PHRASES):
        pluck_bass(audio, t, BASS_ROOTS[pi], 0.075)
        prev_f = None
        for j, deg in enumerate(ph):
            # Calkin-Wilf 分子/分母轻微扰动乐句音级，保持旋律连贯
            a, b = CW[(k + pi * 3) % len(CW)]
            micro = 0 if (a + b) % 3 else (1 if b % 2 else -1)
            d_use = max(0, min(7, deg + micro))
            f = pitch(d_use)
            dur = durs[k]
            accent = 1.0 + (0.09 if (k * BEAT) % GROUP < BEAT else 0.0)
            amp = (0.155 + 0.016 * (pi % 2)) * accent
            slide = prev_f if j == 0 else None
            clarinet(audio, t, f, dur * 1.12, amp, rng, slide_from=slide)
            prev_f = f
            t += dur
            k += 1
        t += 0.20  # 乐句呼吸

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
    print(f"配乐已生成: {path} ({duration:.1f}s, E 混合利底亚, 单簧管抒情版)")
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "st_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "spanning_trees_final.mp4"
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
