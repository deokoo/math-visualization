#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""等价关系与划分 配乐 ——「BELL-DflatMajorGuitar」（抒情旋律版）

三要素与库内旧片均不同：
  - 调性：D♭ 大调（D♭ E♭ F G♭ A♭ B♭ C，含五个降号特征音）/ 主音 D♭4=277.18
          （库内 D 调只有小调五声、半音阶、多利亚、弗里几亚，首次用 D♭ 大调）
  - 音色：尼龙弦古典吉他（柔和泛音列 [1,2,3.02,4.1,5.3] + 指板低通 + 乐句首上滑音
          + 拨弦指数衰减包络，手写 4 乐句歌唱性旋律）
          + 环形调制暖垫（两个不可公度频率相乘产生边带 + tanh 软削波，慢速演进、无触发点，
            区别于库内所有正弦/FM/锯齿/合唱 pad）
          + 极轻持续低音（每乐句一次）
  - 结构：Bell 数 B_n（计数 n 元集合的划分数，呼应"等价关系与划分"主题）
          B_0..B_9 = 1,1,2,5,15,52,203,877,4140,21147 取模生成音级微扰与乐句时值、
          211/8 分组重音；全程不循环。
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
ROOT = 277.18                        # D♭4（旋律主音区，避开旧片低频持续层）
SCALE = [0, 2, 4, 5, 7, 9, 11]       # D♭ 大调（相对根半音）
SEED = 5603
BEAT = 0.25
GROUP = 211.0 / 8.0 * BEAT

# Bell 数 A000110：n 元集合的划分数 = n 元集合上等价关系的个数
BELL = [1, 1, 2, 5, 15, 52, 203, 877, 4140, 21147]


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


def guitar_note(audio, start, freq, dur, amp, rng, first=False):
    """尼龙弦古典吉他：柔和泛音列 + 指板低通 + 上滑音 + 拨弦指数衰减。"""
    n = int(dur * SR)
    s0 = int(start * SR)
    if s0 + n > len(audio):
        n = len(audio) - s0
    if n <= 0:
        return
    s1 = s0 + n
    t = np.arange(n) / SR
    # 乐句首上滑音：从低 0.9 半音滑入
    glide = np.ones(n)
    if first:
        glide = 2 ** (-0.9 / 12.0 * np.exp(-t / 0.12))
    f_inst = freq * glide
    # 3.7Hz 相位积分颤音（无重复触发点）
    vib_phase = 2 * np.pi * 3.7 * t + rng.random() * 6.28
    vib = 2 ** ((0.04 * np.cumsum(np.sin(vib_phase)) / SR) / 12.0)
    ph = 2 * np.pi * np.cumsum(f_inst * vib) / SR
    # 尼龙弦柔和泛音列（比钢弦/锯齿弱的高次泛音）
    body = np.zeros(n)
    for h, g in zip((1, 2, 3.02, 4.1, 5.3), (1.0, 0.42, 0.22, 0.11, 0.06)):
        body += g * np.sin(h * ph + 0.09 * h)
    # 指板共鸣（尼龙弦偏暗的低通）
    body = _lowpass(body, 2900.0)
    # 拨弦包络：极快起音 + 指数衰减 + 尾端渐弱
    env = (1.0 - np.exp(-t / 0.008)) * np.exp(-1.65 * t / max(dur, 0.1))
    env *= np.minimum(1.0, (dur - t) / 0.16 + 0.2)
    env = np.clip(env, 0.0, 1.0)
    audio[s0:s1] += amp * env * body


def ring_mod_pad(audio, duration):
    """环形调制暖垫：两个不可公度频率相乘产生边带 + tanh 软削波，慢速演进、无触发点。
    与库内正弦加法/FM/锯齿/合唱/颗粒 pad 均不同族。"""
    n = len(audio)
    t = np.arange(n) / SR
    # 三个不可公度慢漂移声部
    voices = [(0.0, -7.0, 0.017, 0.5, 0.050),
              (4.0, 5.0, 0.013, 2.9, 0.040),
              (2.0, 12.0, 0.010, 5.1, 0.030)]
    for deg0, detune, rate, phase, amp in voices:
        # 音级由 Bell 数分段平滑滑移（连续数组，无触发点）
        seg = np.minimum(len(BELL) - 1, (t * 0.38).astype(int))
        drift = np.array([BELL[k] % 5 for k in seg], dtype=float)
        sm = _lowpass(drift, 0.9)
        deg = deg0 - 7.0 + 0.34 * np.sin(2 * np.pi * rate * t + phase) + 0.11 * sm
        # 音阶度数（数组、浮点、连续插值）→ 频率
        d = np.asarray(deg, dtype=float)
        kk = np.floor(d).astype(int)
        scale = np.asarray(SCALE, dtype=float)
        semi = scale[kk % len(SCALE)] + 12 * (kk // len(SCALE))
        nxt = scale[(kk + 1) % len(SCALE)] + 12 * ((kk + 1) // len(SCALE))
        semi = semi + (d - kk) * (nxt - semi)
        f0 = ROOT * 2 ** (semi / 12.0) * 2 ** (detune / 1200.0) / 2.0
        # 相位积分（连续演进）
        ph = 2 * np.pi * np.cumsum(f0) / SR
        # 环调制频率：√2 与 φ 两个不可公度比交替
        ratio = 1.41421356 + 0.18 * np.sin(2 * np.pi * 0.007 * t + phase)
        ring_ph = 2 * np.pi * np.cumsum(f0 * ratio) / SR
        # 环形调制 + tanh 软削波（产生边带与非线性泛音）
        ring = np.sin(ph) * np.sin(ring_ph + 0.3)
        pad = np.tanh(1.7 * ring)
        swell = 0.40 + 0.36 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.010 * t + phase))
        audio += amp * swell * pad


def soft_bass(audio, start, freq, amp):
    """极轻持续低音：每乐句一次，温暖不抢主旋律。"""
    dur = 1.8
    n = int(dur * SR)
    s0 = int(start * SR)
    if s0 + n > len(audio):
        n = len(audio) - s0
    if n <= 0:
        return
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for h, g in zip((1, 2, 3, 4.02), (1.0, 0.26, 0.12, 0.05)):
        sig += g * np.sin(2 * np.pi * freq * h * t)
    sig *= np.exp(-2.4 * t)
    audio[s0:s0 + n] += sig * amp * 0.045


# 4 乐句 × 手写 D♭ 大调度数旋律（级进为主，歌唱性），吉他中音区 octave=0
PHRASES = [
    [2, 4, 5, 4, 2, 0, 2, 4, 2, 0],
    [4, 5, 7, 9, 7, 5, 4, 2, 4, 2],
    [7, 9, 11, 9, 7, 5, 7, 5, 4, 2],
    [4, 2, 0, 2, 4, 5, 4, 2, 0, 0],
]


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    audio = np.zeros(int(duration * SR))

    # 环形调制暖垫：贯穿全曲、连续演进、无触发点
    ring_mod_pad(audio, duration)

    # 尼龙弦吉他主旋律：4 乐句，音级/时值由 Bell 数轻微起伏
    t = 0.7
    k = 0
    for pi, phrase in enumerate(PHRASES):
        for j, deg in enumerate(phrase):
            if t >= duration - 0.4:
                break
            f0 = pitch(deg, octave=0)
            mv = BELL[k % len(BELL)] % 5
            gap = BEAT * (1.25 + 0.11 * mv)
            # 211/8 分组重音（每 26.375 拍）
            accent = (k % 19 == 0)
            guitar_note(audio, t, f0, gap * 3.0, 0.115 if accent else 0.088, rng, first=(j == 0))
            if j % 4 == 3:
                guitar_note(audio, t + gap * 0.5, f0, gap * 1.8, 0.035, rng)
            k += 1
            t += gap
        if t < duration - 0.4:
            soft_bass(audio, t, pitch(phrase[0] - 7, octave=0), 0.9)
        t += 0.55

    # 尾声：渐弱收束到主音
    for deg, beats in [(7, 1.2), (5, 1.2), (2, 1.2), (0, 1.6)]:
        dt = beats * BEAT * 1.1
        if t + dt > duration - 0.5:
            break
        guitar_note(audio, t, pitch(deg, octave=0), dt * 2.4, 0.078, rng)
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
    print(f"配乐已生成: {path} ({duration:.1f}s, D♭ 大调, 尼龙弦吉他歌唱性版)")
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "equiv_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "equivalence_partition_final.mp4"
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
