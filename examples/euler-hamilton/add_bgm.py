#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""欧拉图与哈密顿图 配乐 ——「ZIGZAG-BMajorViola」（抒情旋律版）

三要素与库内旧片均不同：
  - 调性：B 大调（B C# D# E F# G# A#，含特征 A#）/ B3=246.94
          库内 B 调只有洛克里亚、旋律小调、利底亚，首次用 B 大调。
  - 音色：中提琴式弓弦连奏（带限锯齿 1..9 次谐波 + 琴体 formant 400/900/2400Hz
          + 5.1Hz 相位积分颤音 + 乐句首 portamento + 柔起音，手写 4 乐句歌唱性旋律）
          + FM 三角波调制暖垫（非正弦 arcsin 三角调制器，慢速演进、无触发点）
          + 极轻拨弦低音（每乐句一次，非脉冲列车）
  - 结构：Euler zigzag 之字形数 A000111（1,1,1,2,5,16,61,272,1385,7936,...，
          呼应"欧拉"）取模生成音级微扰与乐句时值、277/8 分组重音；全程不循环。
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
ROOT = 246.94                        # B3
SCALE = [0, 2, 4, 5, 7, 9, 11]       # B 大调（相对根半音）
SEED = 9001
BEAT = 0.25
GROUP = 277.0 / 8.0 * BEAT

# Euler zigzag 之字形数 A000111（正割/正切 Maclaurin 系数）
ZIG = [1, 1, 1, 2, 5, 16, 61, 272, 1385, 7936, 50521, 353792]


def pitch(deg, octave=0):
    octv, idx = divmod(int(deg), len(SCALE))
    semi = SCALE[idx] + 12 * (octv + octave)
    return ROOT * (2 ** (semi / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, min(n, int(atk * SR)))
    r = max(1, min(n, int(rel * SR)))
    e[:a] = np.linspace(0, 1, a)
    e[-r:] = np.linspace(1, 0, r)
    return e


def _lowpass(x, cutoff):
    a = 1 - np.exp(-2 * np.pi * cutoff / SR)
    y = np.zeros_like(x); acc = 0.0
    av = float(a)
    for i in range(len(x)):
        acc += av * (float(x[i]) - acc)
        y[i] = acc
    return y


def viola_note(audio, start, freq, dur, amp, rng, first=False):
    """中提琴式弓弦连奏：带限锯齿谐波 + 琴体 formant + 相位积分颤音 + portamento。"""
    n = int(dur * SR)
    s0 = int(start * SR)
    if s0 + n > len(audio):
        n = len(audio) - s0
    if n <= 0:
        return
    s1 = s0 + n
    t = np.arange(n) / SR
    # 乐句首 portamento：从低 0.8 半音滑入
    glide = np.ones(n)
    if first:
        glide = 2 ** (-0.8 / 12.0 * np.exp(-t / 0.14))
    f_inst = freq * glide
    # 5.1Hz 相位积分颤音（无重复触发点）
    vib_phase = 2 * np.pi * 5.1 * t + rng.random() * 6.28
    vib = 2 ** ((0.055 * np.cumsum(np.sin(vib_phase)) / SR) / 12.0)
    ph = 2 * np.pi * np.cumsum(f_inst * vib) / SR
    # 带限锯齿 1..9 次谐波
    body = np.zeros(n)
    for h in range(1, 10):
        body += (1.0 / (h ** 1.05)) * np.sin(h * ph + 0.13 * h)
    # 琴体共振峰（中提琴：偏低的小提琴）
    body += 0.28 * np.sin(2 * np.pi * 420 * t) * body
    body += 0.16 * np.sin(2 * np.pi * 920 * t) * body
    body += 0.09 * np.sin(2 * np.pi * 2400 * t) * body
    body = _lowpass(body, 3600.0)
    # 弓压包络：柔起音 + 缓慢衰减 + 尾端渐弱
    env = (1.0 - np.exp(-t / 0.045)) * np.exp(-0.85 * t / max(dur, 0.1))
    env *= np.minimum(1.0, (dur - t) / 0.18 + 0.2)
    env = np.clip(env, 0.0, 1.0)
    audio[s0:s1] += amp * env * body


def fm_triangle_pad(audio, duration):
    """FM 三角波调制暖垫（非正弦调制器，避开纯正弦同族撞车），慢速演进、无触发点。"""
    n = len(audio)
    t = np.arange(n) / SR
    # 三个不可公度慢漂移声部
    voices = [(0.0, -9.0, 0.019, 0.4, 0.052),
              (4.0, 6.0, 0.014, 2.3, 0.041),
              (2.0, 13.0, 0.011, 4.7, 0.031)]
    for deg0, detune, rate, phase, amp in voices:
        # 音级由 Euler zigzag 数分段平滑滑移（连续数组，无触发点）
        seg = np.minimum(len(ZIG) - 1, (t * 0.42).astype(int))
        drift = np.array([ZIG[k] % 5 for k in seg], dtype=float)
        sm = _lowpass(drift, 0.9)
        deg = deg0 - 7.0 + 0.32 * np.sin(2 * np.pi * rate * t + phase) + 0.12 * sm
        # 音阶度数（数组、浮点、连续插值）→ 频率
        d = np.asarray(deg, dtype=float)
        kk = np.floor(d).astype(int)
        scale = np.asarray(SCALE, dtype=float)
        semi = scale[kk % len(SCALE)] + 12 * (kk // len(SCALE))
        nxt = scale[(kk + 1) % len(SCALE)] + 12 * ((kk + 1) // len(SCALE))
        semi = semi + (d - kk) * (nxt - semi)
        f0 = ROOT * 2 ** (semi / 12.0) * 2 ** (detune / 1200.0)
        # 相位积分（连续演进）
        ph = 2 * np.pi * np.cumsum(f0) / SR
        mod_ph = 2 * np.pi * np.cumsum(f0 * 1.5) / SR
        # 非正弦三角调制器（arcsin(sin) 三角波），调制指数缓慢演进
        tri_mod = (2.0 / np.pi) * np.arcsin(np.sin(mod_ph + 0.3))
        idx = 1.4 + 1.1 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.013 * t + phase))
        carrier = np.sin(ph + idx * tri_mod)
        # 五度叠层（弱）
        carrier += 0.18 * np.sin(1.5 * ph + 0.7 * idx * tri_mod)
        swell = 0.42 + 0.36 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.011 * t + phase))
        audio += amp * swell * carrier


def pizz_bass(audio, start, freq, amp):
    """极轻拨弦低音：每乐句一次，温暖不抢主旋律。"""
    dur = 1.5
    n = int(dur * SR)
    s0 = int(start * SR)
    if s0 + n > len(audio):
        n = len(audio) - s0
    if n <= 0:
        return
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for h, g in zip((1, 2, 3, 4.03), (1.0, 0.3, 0.15, 0.06)):
        sig += g * np.sin(2 * np.pi * freq * h * t)
    sig *= np.exp(-3.1 * t)
    audio[s0:s0 + n] += sig * amp * 0.05


# 4 乐句 × 手写 B 大调度数旋律（级进为主，歌唱性），中提琴中音区 octave=0
PHRASES = [
    [0, 2, 4, 2, 0, 6, 5, 4, 2, 0],
    [4, 5, 7, 5, 4, 2, 4, 2, 0, 0],
    [7, 9, 11, 9, 7, 5, 7, 5, 4, 2],
    [4, 2, 0, 2, 4, 5, 4, 2, 0, 0],
]


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    audio = np.zeros(int(duration * SR))

    # FM 三角波暖垫：贯穿全曲、连续演进、无触发点
    fm_triangle_pad(audio, duration)

    # 中提琴主旋律：4 乐句，音级/时值由 Euler zigzag 数轻微起伏
    t = 0.7
    k = 0
    for pi, phrase in enumerate(PHRASES):
        for j, deg in enumerate(phrase):
            if t >= duration - 0.4:
                break
            f0 = pitch(deg, octave=0)
            mv = ZIG[k % len(ZIG)] % 5
            gap = BEAT * (1.28 + 0.10 * mv)
            # 277/8 分组重音（每 34.625 拍）
            accent = (k % 23 == 0)
            viola_note(audio, t, f0, gap * 3.2, 0.135 if accent else 0.10, rng, first=(j == 0))
            if j % 4 == 3:
                viola_note(audio, t + gap * 0.5, f0, gap * 2.0, 0.04, rng)
            k += 1
            t += gap
        if t < duration - 0.4:
            pizz_bass(audio, t, pitch(phrase[0] - 7, octave=0), 0.9)
        t += 0.58

    # 尾声：渐弱收束到主音
    for deg, beats in [(7, 1.2), (5, 1.2), (2, 1.2), (0, 1.6)]:
        dt = beats * BEAT * 1.1
        if t + dt > duration - 0.5:
            break
        viola_note(audio, t, pitch(deg, octave=0), dt * 2.6, 0.09, rng)
        t += dt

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
    print(f"配乐已生成: {path} ({duration:.1f}s, B 大调, 中提琴歌唱性版)")
    print(f"  音符数 {k}，前 8 音度: {[PHRASES[0][i % len(PHRASES[0])] for i in range(8)]}")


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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "euler_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "euler_hamilton_final.mp4"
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
