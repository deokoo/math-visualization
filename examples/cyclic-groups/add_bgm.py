#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""循环群 配乐 ——「ORDER-DbLydianSax」（抒情旋律版）

三要素与库内旧片均不同：
  - 调性：D♭ 利底亚（D♭ E♭ F G A♭ B♭ C，含特征 ♯4=G）/ 主旋律根音 D♭4=277.18
          库内 D♭ 只有早期 D♭ 大调（D♭2）与 A♭ 大调，首次用 D♭ 利底亚与 D♭4 音区。
  - 音色：中音萨克斯风连奏（带限谐波 1..11 + 管体共振峰 600/1300/2500Hz
          + 柔和气息噪声 + 4.6Hz 相位积分颤音 + 乐句首 portamento，手写 4 乐句歌唱性旋律）
          + 连续演进「簧弦混合暖垫」（三声部不可公度慢漂移，非整数谐波权重
          [1,0.37,0.21,0.13,0.07]，无触发点）+ 极轻拨弦低音
  - 结构：Z_12 元素阶序列 (1,12,6,4,3,12,2,12,3,4,6,1) 决定乐句时值起伏与重音，
          293/8 分组重音；全程不循环。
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
ROOT = 277.18                        # D♭4（主旋律音区）
PAD_ROOT = 138.59                    # D♭3
SCALE = [0, 2, 4, 6, 7, 9, 11]       # D♭ 利底亚（♯4 = G）
SEED = 12047
BEAT = 0.25
GROUP = 293.0 / 8.0 * BEAT
# Z_12 中每个元素的阶：呼应「循环群的阶」
ORDER_SEQ = [1, 12, 6, 4, 3, 12, 2, 12, 3, 4, 6, 1]


def pitch(deg, octave=0, root=ROOT):
    octv, idx = divmod(int(deg), len(SCALE))
    semi = SCALE[idx] + 12 * (octv + octave)
    return root * (2 ** (semi / 12.0))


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


def sax_note(audio, start, freq, dur, amp, rng, first=False):
    """中音萨克斯风连奏：带限谐波 + 管体共振峰 + 气息噪声 + 相位积分颤音 + portamento。"""
    n = int(dur * SR)
    s0 = int(start * SR)
    if s0 + n > len(audio):
        n = len(audio) - s0
    if n <= 0:
        return
    s1 = s0 + n
    t = np.arange(n) / SR
    glide = np.ones(n)
    if first:
        glide = 2 ** (-0.9 / 12.0 * np.exp(-t / 0.16))
    vib_phase = 2 * np.pi * 4.6 * t + rng.random() * 6.28
    vib = 2 ** ((0.048 * np.cumsum(np.sin(vib_phase)) / SR) / 12.0)
    ph = 2 * np.pi * np.cumsum(freq * glide * vib) / SR
    # 萨克斯管体：奇偶谐波皆丰富，高次柔和
    weights = [1.0, 0.62, 0.42, 0.28, 0.22, 0.15, 0.12, 0.08, 0.06, 0.04, 0.03]
    body = np.zeros(n)
    for h, g in enumerate(weights, start=1):
        body += g * np.sin(h * ph + 0.09 * h)
    # 管体共振峰（中音萨克斯：600 / 1300 / 2500Hz）
    body += 0.30 * np.sin(2 * np.pi * 600 * t) * body
    body += 0.17 * np.sin(2 * np.pi * 1300 * t) * body
    body += 0.08 * np.sin(2 * np.pi * 2500 * t) * body
    # 柔和气息噪声
    breath = _lowpass(rng.standard_normal(n), 2600.0) * 0.035
    body = _lowpass(body, 4100.0) + breath
    env = (1.0 - np.exp(-t / 0.065)) * np.exp(-0.55 * t / max(dur, 0.1))
    env *= np.minimum(1.0, (dur - t) / 0.22 + 0.15)
    env = np.clip(env, 0.0, 1.0)
    audio[s0:s1] += amp * env * body


def reed_string_pad(audio, duration):
    """连续演进簧弦混合暖垫：非整数谐波权重，三声部不可公度慢漂移，无触发点。"""
    n = len(audio)
    t = np.arange(n) / SR
    voices = [(0.0, -7.0, 0.013, 0.5, 0.048),
              (4.0,  5.0, 0.017, 2.6, 0.038),
              (2.0, 12.0, 0.011, 4.4, 0.030)]
    weights = [1.0, 0.37, 0.21, 0.13, 0.07]
    for deg0, detune, rate, phase, amp in voices:
        # 由元素阶序列做平滑慢速音级漂移（数组范式，连续相位积分）
        seg = np.minimum(len(ORDER_SEQ) - 1, (t * 0.36).astype(int))
        drift = np.array([ORDER_SEQ[k] % 5 for k in seg], dtype=float)
        sm = _lowpass(drift, 0.7)
        d = deg0 - 7.0 + 0.30 * np.sin(2 * np.pi * rate * t + phase) + 0.11 * sm
        kk = np.floor(d).astype(int)
        scale = np.asarray(SCALE, dtype=float)
        semi = scale[kk % len(SCALE)] + 12 * (kk // len(SCALE))
        nxt = scale[(kk + 1) % len(SCALE)] + 12 * ((kk + 1) // len(SCALE))
        semi = semi + (d - kk) * (nxt - semi)
        f0 = PAD_ROOT * 2 ** (semi / 12.0) * 2 ** (detune / 1200.0)
        ph = 2 * np.pi * np.cumsum(f0) / SR
        sig = np.zeros(n)
        for h, g in enumerate(weights, start=1):
            sig += g * np.sin(h * ph + 0.21 * h)
        swell = 0.44 + 0.34 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.012 * t + phase))
        audio += amp * swell * sig


def pizz_bass(audio, start, freq, amp):
    """极轻拨弦低音：每乐句一次，温暖不抢主旋律。"""
    dur = 1.6
    n = int(dur * SR)
    s0 = int(start * SR)
    if s0 + n > len(audio):
        n = len(audio) - s0
    if n <= 0:
        return
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for h, g in zip((1, 2, 3.02, 4.07), (1.0, 0.28, 0.13, 0.05)):
        sig += g * np.sin(2 * np.pi * freq * h * t)
    sig *= np.exp(-2.9 * t)
    audio[s0:s0 + n] += sig * amp * 0.045


# 4 乐句 × 手写 D♭ 利底亚度数旋律（级进为主，歌唱性）
PHRASES = [
    [0, 2, 4, 6, 4, 2, 0, 4, 2, 0],
    [4, 6, 7, 6, 4, 2, 4, 2, 0, 0],
    [7, 9, 11, 9, 7, 6, 4, 6, 4, 2],
    [4, 2, 0, 2, 4, 6, 4, 2, 0, 0],
]


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    audio = np.zeros(int(duration * SR))

    reed_string_pad(audio, duration)

    t = 0.55
    k = 0
    for pi, phrase in enumerate(PHRASES):
        for j, deg in enumerate(phrase):
            if t >= duration - 0.4:
                break
            f0 = pitch(deg, octave=0)
            mv = ORDER_SEQ[k % len(ORDER_SEQ)]
            gap = BEAT * (1.18 + 0.055 * mv)
            accent = (k % 25 == 0) or (abs((t % GROUP) - 0.0) < gap)
            sax_note(audio, t, f0, gap * 3.3, 0.125 if accent else 0.098, rng, first=(j == 0))
            if j % 4 == 3:
                sax_note(audio, t + gap * 0.5, f0, gap * 2.1, 0.036, rng)
            k += 1
            t += gap
        if t < duration - 0.4:
            pizz_bass(audio, t, pitch(phrase[0] - 7, octave=0), 0.9)
        t += 0.52

    for deg, beats in [(7, 1.2), (4, 1.2), (2, 1.2), (0, 1.8)]:
        dt = beats * BEAT * 1.12
        if t + dt > duration - 0.45:
            break
        sax_note(audio, t, pitch(deg, octave=0), dt * 2.7, 0.088, rng)
        t += dt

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
    print(f"配乐已生成: {path} ({duration:.1f}s, D♭ 利底亚, 萨克斯歌唱性版)")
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "cg_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "cyclic_groups_final.mp4"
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
