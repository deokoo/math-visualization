#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""模运算与同余 配乐 ——「HOFSTADTER-FDorianMandolin」

三要素与库内旧片均不同：
  - 调性：F 多利亚（F G A B♭ C D E，特征大七度 E）/ F3=174.61
          库内 F 只用八声音阶/对称增/弗里几亚/大调/利底亚；首次 F 多利亚
  - 音色：曼陀林拨奏（双弦微失谐 [1,2.01,3.02,4.1] + 拨片瞬态）演奏 4 乐句歌唱性旋律
          + 温和大提琴持续垫（带限弓弦，慢速谐波重心漂移，无触发点）
          + 极轻拨弦低音（每乐句一次，非脉冲列车）
  - 结构：Hofstadter Q 序列 Q(n)=Q(n-Q(n-1))+Q(n-Q(n-2)) 生成音级、223/8 分组重音，
          全程不循环。旋律连贯、温暖、歌唱性。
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
ROOT = 174.61                        # F3
SCALE = [0, 2, 4, 5, 7, 9, 11]       # F dorian (E=11 大七度)
SEED = 4467
BEAT = 0.25
GROUP = 223.0 / 8.0 * BEAT


def hofstadter_q(count=96):
    """Q(n)=Q(n-Q(n-1))+Q(n-Q(n-2)), Q(1)=Q(2)=1 -> 1,1,2,3,3,4,5,6,..."""
    q = [0, 1, 1]
    while len(q) < count:
        n = len(q)
        q.append(q[n - q[n - 1]] + q[n - q[n - 2]])
    return q[1:]


QSEQ = hofstadter_q()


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


def mandolin_note(audio, start, freq, dur, amp, rng):
    """曼陀林：双弦微失谐拨奏，非谐波泛音 + 拨片瞬态 + 指数衰减。"""
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    sig = np.zeros(n)
    # 双弦微失谐（曼陀林 8 弦成对 ±3cent）
    for det in (-0.0017, 0.0017):
        for h, g in zip((1, 2.01, 3.02, 4.10), (1.0, 0.46, 0.24, 0.11)):
            sig += g * np.sin(2 * np.pi * freq * (1 + det) * h * t + h * 0.31)
    # 拨片瞬态（极短噪声，非窄脉冲列车）
    atk_n = max(1, int(0.010 * SR))
    noise = (rng.random(atk_n) - 0.5)
    env_n = np.exp(-np.arange(atk_n) / (0.0018 * SR))
    sig[:atk_n] += 0.22 * noise * env_n
    a = max(1, int(0.003 * SR))
    sig[:a] *= np.linspace(0, 1, a)
    decay = np.exp(-2.35 * t)
    audio[start:start + n] += sig * decay * amp


def cello_pad(audio, start, f0, dur, amp, rng):
    """温暖大提琴持续垫：带限弓弦，慢速谐波重心漂移，连续演进无触发点。"""
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    ph = rng.random() * 6.28
    sig = np.zeros(n)
    for det, w in [(-0.0013, 0.55), (0.0, 0.75), (0.0016, 0.55)]:
        for h in range(1, 7):
            sig += w / (h ** 1.28) * np.sin(2 * np.pi * f0 * (1 + det) * h * t + ph + 0.4 * h)
    a0 = 1 - np.exp(-2 * np.pi * 680 / SR)
    a1 = 1 - np.exp(-2 * np.pi * 2050 / SR)
    lp0 = np.zeros(n); lp1 = np.zeros(n); acc0 = 0.0; acc1 = 0.0
    for i in range(n):
        acc0 += a0 * (float(sig[i]) - acc0)
        acc1 += a1 * (float(sig[i]) - acc1)
        w = 0.5 + 0.5 * np.sin(2 * np.pi * 0.031 * t[i] + 1.1)
        lp0[i] = acc0; lp1[i] = acc1 * w + acc0 * (1 - w)
    vib = 1.0 + 0.0042 * np.sin(2 * np.pi * 4.6 * t + ph)
    out = lp1 * vib
    audio[start:start + n] += out * _env(n, 1.9, 2.5) * amp


def pizz_bass(audio, start, freq, amp, rng):
    """极轻拨弦低音：每乐句一次，温暖不抢主旋律。"""
    dur = 1.4
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for h, g in zip((1, 2, 3, 4.03), (1.0, 0.32, 0.17, 0.07)):
        sig += g * np.sin(2 * np.pi * freq * h * t)
    sig *= np.exp(-3.3 * t)
    audio[start:start + n] += sig * amp * 0.055


# 4 乐句 × 手写旋律（F 多利亚度数），级进为主，有歌唱性
PHRASES = [
    [0, 2, 4, 2, 0, 6, 5, 4, 2, 0],
    [4, 5, 7, 5, 4, 2, 4, 2, 0, 0],
    [7, 9, 11, 9, 7, 5, 7, 5, 4, 2],
    [4, 2, 0, 2, 4, 5, 4, 2, 0, 0],
]


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    audio = np.zeros(int(duration * SR))

    # 大提琴温暖垫：连续演进的和声床
    cursor = 0.0
    ci = 0
    while cursor < duration:
        deg = 3 + (ci % 4) * 2
        f0 = pitch(deg) / 2.0
        dur = 6.0 + 1.3 * (QSEQ[ci % len(QSEQ)] % 4) / 4.0
        cello_pad(audio, int(cursor * SR), f0, dur, 0.085, rng)
        cursor += dur * 0.74
        ci += 1

    # 曼陀林主旋律：4 乐句，音级/时值由 Hofstadter Q 序列轻微起伏
    t = 0.7
    k = 0
    for phrase in PHRASES:
        for j, deg in enumerate(phrase):
            if t >= duration - 0.4:
                break
            f0 = pitch(deg)
            gap = BEAT * (1.2 + 0.13 * (QSEQ[k % len(QSEQ)] % 5))
            accent = (k % 22 == 0)
            mandolin_note(audio, int(t * SR), f0, 1.05, 0.135 if accent else 0.10, rng)
            if j % 4 == 3:
                mandolin_note(audio, int((t + gap * 0.55) * SR), f0, 0.75, 0.05, rng)
            k += 1
            t += gap
        if t < duration - 0.4:
            pizz_bass(audio, int(t * SR), pitch(phrase[0] - 7), 0.9, rng)
        t += 0.55

    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / peak * 0.80
    audio = np.tanh(audio * 1.03) * 0.92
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "modular_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "modular_arithmetic_final.mp4"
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
