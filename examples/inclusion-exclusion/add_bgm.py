#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""容斥原理 配乐 ——「INCLUSION-DHarmMajHarmonica」（抒情旋律版）

三要素与库内旧片均不同：
  - 调性：D 和声大调（D E F# G A Bb C#，特征降六级 Bb）/ 主旋律 D4=293.66；
          库内 D 调有自然大调、多利亚、弗里几亚、半音阶、小调五声，首次和声大调。
  - 音色：十孔口琴连奏（双自由簧微失谐 4.2 cents + 奇次谐波略增强 + 4.4Hz 手颤
          + 气息噪声 + 乐句首 portamento，手写 4 乐句歌唱性旋律）
          + 连续演进 Leslie 慢速旋转音箱电风琴暖垫（Doppler 频移与音量颤动、
          三声部不可公度慢漂移、无触发点）
          + 极轻拨弦低音（每乐句一次，非脉冲列车）
  - 结构：Mersenne 数 2^n-1 (1,3,7,15,31,63,127,255) 映射音符时值
          （呼应容斥的 2^n 个子集）、439/8 分组重音；全程不循环。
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
ROOT = 293.66                       # D4
SCALE = [0, 2, 4, 5, 7, 8, 11]      # D 和声大调（含 Bb=8, C#=11）
SEED = 43907
BEAT = 0.25
GROUP = 439.0 / 8.0 * BEAT

MERSENNE = [1, 3, 7, 15, 31, 63, 127, 255]
DUR_MAP = {m: 0.30 + 0.42 * (np.log2(m) / 8.0) for m in MERSENNE}

PHRASES = [
    [0, 2, 3, 4, 5, 4, 2, 0],
    [2, 4, 5, 6, 5, 4, 2, 3],
    [4, 5, 6, 5, 4, 3, 2, 0],
    [6, 5, 4, 3, 2, 1, 2, 0],
]
PAD_ROOTS = [146.83, 185.00, 220.00]  # D3 / F#3 / A3
BASS_ROOTS = [146.83, 116.54, 110.00, 146.83]  # D3 / Bb2 / A2 / D3


def pitch(deg, octave=0):
    octv, idx = divmod(int(deg), len(SCALE))
    semi = SCALE[idx] + 12 * (octv + octave)
    return ROOT * (2 ** (semi / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, min(n, int(atk * SR)))
    r = max(1, min(n, int(rel * SR)))
    e[:a] = np.linspace(0, 1, a) ** 1.25
    e[-r:] = np.linspace(1, 0, r) ** 1.2
    return e


def harmonica(audio, start, freq, dur, amp, rng, slide_from=None):
    """十孔口琴连奏：双自由簧微失谐 + 奇次谐波增强 + 手颤 + 气息噪声。"""
    i0 = int(start * SR)
    n = min(int(dur * SR), len(audio) - i0)
    if n < 200:
        return
    t = np.arange(n) / SR
    f = np.full(n, float(freq))
    if slide_from:
        f = slide_from + (freq - slide_from) * np.exp(-t / 0.075)
    hand = 1.0 + 0.0044 * np.sin(2 * np.pi * 4.4 * t) * np.minimum(1.0, t / 0.35)
    phase = 2 * np.pi * np.cumsum(f * hand) / SR
    phase2 = 2 * np.pi * np.cumsum(f * 1.00242 * hand) / SR  # 双簧 4.2 cents 失谐
    sig = np.zeros(n)
    for k in range(1, 8):
        weight = 1.0 / k ** 1.28 * (1.25 if k % 2 == 1 else 0.72)
        sig += weight * np.sin(k * phase + 0.07 * k)
        sig += 0.58 * weight * np.sin(k * phase2 + 0.19 * k)
    sig /= np.max(np.abs(sig)) + 1e-9
    # 柔和吹气噪声（带通近似）
    air = rng.normal(0, 1, n)
    air = np.convolve(air, np.ones(18) / 18, mode="same")
    air -= np.convolve(air, np.ones(220) / 220, mode="same")
    sig += 0.022 * air
    sig = np.tanh(1.15 * sig) * 0.90
    env = _env(n, 0.075, 0.14)
    audio[i0:i0 + n] += amp * env * sig


def leslie_pad(audio, duration):
    """连续演进 Leslie 慢速旋转音箱电风琴暖垫：无触发点、三声部不可公度慢漂移。"""
    n = len(audio)
    t = np.arange(n) / SR
    rates = [0.131, 0.167, 0.109]
    amps = [0.050, 0.038, 0.028]
    for voice, (base, rate, amp) in enumerate(zip(PAD_ROOTS, rates, amps)):
        # 旋转音箱：Doppler 频移 + 左右声道幅度旋转的合成单声道近似
        spin = 2 * np.pi * rate * t + voice * 1.9
        doppler = 1.0 + 0.0026 * np.sin(spin)
        f = base * (1.0 + 0.0012 * np.sin(2 * np.pi * (0.023 + 0.007 * voice) * t + voice)) * doppler
        phase = 2 * np.pi * np.cumsum(f) / SR
        # 柔和电风琴谐波 1..4（奇数主导）+ 连续磁通缓慢演进
        sig = (np.sin(phase)
               + 0.34 * np.sin(2 * phase + 0.5 * voice)
               + 0.22 * np.sin(3 * phase + 0.9 * voice)
               + 0.09 * np.sin(4 * phase + 1.3 * voice))
        sig /= 1.65
        trem = 0.68 + 0.32 * (0.5 + 0.5 * np.cos(spin + 0.7))
        audio[:] += amp * trem * sig


def pluck_bass(audio, start, freq, amp, rng):
    i0 = int(start * SR)
    n = min(int(1.15 * SR), len(audio) - i0)
    if n < 200:
        return
    t = np.arange(n) / SR
    sig = (2 / np.pi) * np.arcsin(np.sin(2 * np.pi * freq * t))
    sig += 0.16 * np.sin(4 * np.pi * freq * t + 0.4)
    env = np.exp(-t / 0.45) * np.minimum(1.0, t / 0.014)
    audio[i0:i0 + n] += amp * env * sig


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    n = int(duration * SR)
    audio = np.zeros(n)
    leslie_pad(audio, duration)

    flat = [d for ph in PHRASES for d in ph]
    idx_m = [MERSENNE[(i + (i // 8)) % len(MERSENNE)] for i in range(len(flat))]
    raw = [DUR_MAP[m] for m in idx_m]
    scale_t = (duration - 0.7) / sum(raw)
    durs = [d * scale_t for d in raw]

    t = 0.35
    k = 0
    for pi, ph in enumerate(PHRASES):
        pluck_bass(audio, t, BASS_ROOTS[pi], 0.080, rng)
        prev_f = None
        for j, deg in enumerate(ph):
            f = pitch(deg)
            dur = durs[k]
            accent = 1.0 + (0.10 if (k * BEAT) % GROUP < BEAT else 0.0)
            amp = (0.17 + 0.016 * (pi % 2)) * accent
            slide = prev_f if j == 0 else None
            harmonica(audio, t, f, dur * 1.12, amp, rng, slide_from=slide)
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
    print(f"配乐已生成: {path} ({duration:.1f}s, D 和声大调, 口琴抒情版)")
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "ie_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "inclusion_exclusion_final.mp4"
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
