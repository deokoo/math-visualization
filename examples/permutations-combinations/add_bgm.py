#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""排列与组合 配乐 ——「CATALAN-CSharpMixolydianCleanGuitar」（抒情旋律版）

三要素与库内旧片均不同：
  - 调性：C♯ 混合利底亚（C♯ D♯ E♯ F♯ G♯ A♯ B，特征小七度 B）/ 主旋律 C♯5=554.37
          库内 C♯ 此前只有全音阶、多利亚、自然小调，首次用 C♯ 混合利底亚与 C♯5 主音。
  - 音色：清音电吉他连奏（电磁拾音器频响峰 ~2.2kHz + 柔和 1..7 次谐波 + 4.6Hz 相位积分揉弦
          + 乐句首滑音 portamento + 轻拨片起音，手写 4 乐句歌唱性旋律）
          + 三抽头微延迟闪烁云垫（6 声部不可公度慢漂移正弦簇 + 3 个互质短延迟抽头
          0.037/0.053/0.079s，无触发点、连续演进，全新范式）
          + 极轻拨弦低音
  - 结构：Catalan 数 1,1,2,5,14,42,132,429,1430,4862（组合计数主题）对数压缩
          驱动音符时值与乐句加花，503/8 分组重音；全程不循环。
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
ROOT = 554.37                       # C#5
SCALE = [0, 2, 4, 5, 7, 9, 10]      # C# 混合利底亚
SEED = 50307
BEAT = 0.25
GROUP = 503.0 / 8.0 * BEAT

CATALAN = [1, 1, 2, 5, 14, 42, 132, 429, 1430, 4862]
DUR_MAP = {k: 0.32 + 0.052 * ((k * 5) % 13) for k in range(1, 11)}

# 手写 4 乐句歌唱性旋律（A 自然大调音级，级进为主 + 大七度特色音 6）
PHRASES = [
    [0, 1, 2, 3, 4, 3, 2, 1],
    [2, 3, 4, 6, 7, 6, 4, 3],
    [4, 5, 6, 7, 8, 7, 6, 4],
    [5, 4, 3, 2, 1, 2, 0, 0],
]
PAD_FREQS = [277.18, 830.61, 554.37, 698.46, 1396.91, 1108.73]  # C#4 G#5 C#5 F5 F6 C#6
BASS_ROOTS = [138.59, 92.50, 103.83, 138.59]                     # C#2 F#2 G#2 C#2


def pitch(deg, octave=0):
    octv, idx = divmod(int(deg), len(SCALE))
    semi = SCALE[idx] + 12 * (octv + octave - 1)
    return ROOT * (2 ** (semi / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, min(n, int(atk * SR)))
    r = max(1, min(n, int(rel * SR)))
    e[:a] = np.linspace(0, 1, a) ** 1.2
    e[-r:] = np.linspace(1, 0, r) ** 1.3
    return e


def clean_guitar(audio, start, freq, dur, amp, rng):
    """清音电吉他连奏：电磁拾音器频响 + 柔和 1..7 次谐波 + 相位积分揉弦 + portamento."""
    i0 = int(start * SR)
    n = min(int(dur * SR), len(audio) - i0)
    if n < 200:
        return
    t = np.arange(n) / SR
    # 乐句首上滑音 portamento（45ms）
    glide = 1.0 - 0.018 * np.exp(-t / 0.045)
    vib = 0.0036 * np.sin(2 * np.pi * 4.6 * t + 0.7) * np.minimum(1.0, t / 0.25)
    phase = 2 * np.pi * np.cumsum(freq * glide * (1.0 + vib)) / SR
    # 单线圈拾音器频响：~2200Hz 谐振峰，高频柔降
    sig = np.zeros(n)
    for h in range(1, 8):
        fh = freq * h
        pickup = (1.0 + 0.55 * np.exp(-0.5 * ((fh - 2200.0) / 950.0) ** 2)) / (h ** 1.45)
        sig += pickup * np.sin(h * phase + 0.22 * h)
    sig /= 1.65
    # 轻拨片起音（8ms 柔和噪声瞬态）
    pick_n = min(n, int(0.010 * SR))
    sig[:pick_n] += 0.05 * rng.standard_normal(pick_n) * np.exp(-np.arange(pick_n) / (0.0025 * SR))
    env = _env(n, 0.022, 0.30) * (0.88 + 0.12 * np.exp(-t / 0.9))
    audio[i0:i0 + n] += amp * env * sig


def shimmer_cloud_pad(audio, duration, rng):
    """三抽头微延迟闪烁云垫：6 声部不可公度慢漂移正弦簇 + 3 个互质短延迟，无触发点。"""
    n = len(audio)
    t = np.arange(n) / SR
    cloud = np.zeros(n)
    rates = [0.017, 0.023, 0.031, 0.013, 0.029, 0.019]
    for j, f0 in enumerate(PAD_FREQS):
        drift = 0.0018 * np.sin(2 * np.pi * rates[j] * t + j * 0.83)
        ph = 2 * np.pi * np.cumsum(f0 * (1.0 + drift)) / SR
        breath = 0.55 + 0.45 * np.sin(2 * np.pi * (0.011 + 0.0037 * j) * t + j * 1.21) ** 2
        cloud += (0.11 / (1 + 0.22 * j)) * breath * (
            np.sin(ph) + 0.24 * np.sin(2 * ph + 0.4) + 0.08 * np.sin(3 * ph + 1.1))
    # 三抽头互质短延迟（0.037 / 0.053 / 0.079 s），低增益反馈式叠加，柔化高频
    wet = np.zeros(n)
    for d, g in ((0.037, 0.24), (0.053, 0.19), (0.079, 0.14)):
        k = int(d * SR)
        wet[k:] += g * cloud[:-k]
    cloud = cloud + wet
    # 一阶低通 2600Hz，消除短延迟的金属梳齿感
    a = 1.0 - np.exp(-2 * np.pi * 2600.0 / SR)
    lp = np.zeros(n)
    acc = 0.0
    for i in range(n):
        acc += a * (float(cloud[i]) - acc)
        lp[i] = acc
    fade_in = np.minimum(1.0, 0.35 + 0.65 * t / 10.0)
    audio[:] += 0.115 * lp * fade_in


def pluck_bass(audio, start, freq, amp):
    i0 = int(start * SR)
    n = min(int(1.5 * SR), len(audio) - i0)
    if n < 200:
        return
    t = np.arange(n) / SR
    sig = (2 / np.pi) * np.arcsin(np.sin(2 * np.pi * freq * t))
    sig += 0.11 * np.sin(4 * np.pi * freq * t + 0.3)
    env = np.exp(-t / 0.62) * np.minimum(1.0, t / 0.018)
    audio[i0:i0 + n] += amp * env * sig


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    n = int(duration * SR)
    audio = np.zeros(n)
    shimmer_cloud_pad(audio, duration, rng)

    flat = [d for ph in PHRASES for d in ph]
    raw = [DUR_MAP[1 + ((i + (i // 8) * 2) % len(CATALAN))] for i in range(len(flat))]
    scale_t = (duration - 0.8) / sum(raw)
    durs = [d * scale_t for d in raw]

    t = 0.35
    k = 0
    for pi, ph in enumerate(PHRASES):
        pluck_bass(audio, t, BASS_ROOTS[pi], 0.055)
        for j, deg in enumerate(ph):
            c = CATALAN[(k + pi * 3) % len(CATALAN)]
            micro = 0 if c in (1, 2, 5) else (1 if c in (14, 42, 132) else -1)
            d_use = max(0, min(8, deg + micro))
            f = pitch(d_use)
            dur = durs[k]
            accent = 1.0 + (0.08 if (k * BEAT) % GROUP < BEAT else 0.0)
            amp = (0.155 + 0.014 * (pi % 2)) * accent
            clean_guitar(audio, t, f, dur * 1.32, amp, rng)
            t += dur
            k += 1
        t += 0.24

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
    print(f"配乐已生成: {path} ({duration:.1f}s, C# 混合利底亚, 清音电吉他抒情版)")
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "pc_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "permutations_combinations_final.mp4"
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
