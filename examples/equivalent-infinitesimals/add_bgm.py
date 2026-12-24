#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""等价无穷小与重要极限 配乐 ——「LIMIT-GDorianWhistle」（抒情旋律版）

三要素与库内旧片均不同：
  - 调性：G 多利亚（G A B♭ C D E F，特征小三度 B♭ 与大六度 E）/ 主旋律 G4=392.00；
          暖垫根音 C4=261.63（库内 G 调仅 Hijaz / 利底亚，首次多利亚）。
  - 音色：爱尔兰锡笛连奏（以基频与轻二/三次谐波为主 + 吹气噪声 + 4.2Hz 相位积分颤音
          + 乐句首 portamento，手写 4 乐句歌唱性旋律）+ 连续「相位失真玻璃和声垫」
          （三声部 cos(ωt + β·sin(ω2 t)) 不可公度慢漂移，无触发点）+ 极轻拨弦低音。
  - 结构：音符间隔按「收敛数列剩余误差」逐步收紧（呼应 x→0 逼近极限），
          313/8 分组重音；全程不循环。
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
ROOT = 392.00                        # G4（主旋律音区）
PAD_ROOT = 261.63                    # C4（玻璃和声垫根音）
SCALE = [0, 2, 3, 5, 7, 9, 10]       # G 多利亚
SEED = 31337
BEAT = 0.28
GROUP = 313.0 / 8.0 * BEAT


def pitch(deg, octave=0, root=ROOT):
    octv, idx = divmod(int(deg), len(SCALE))
    semi = SCALE[idx] + 12 * (octv + octave)
    return root * (2 ** (semi / 12.0))


def _lowpass(x, cutoff):
    a = 1 - np.exp(-2 * np.pi * cutoff / SR)
    y = np.zeros_like(x); acc = 0.0
    av = float(a)
    for i in range(len(x)):
        acc += av * (float(x[i]) - acc)
        y[i] = acc
    return y


def whistle_note(audio, start, freq, dur, amp, rng, first=False):
    """爱尔兰锡笛连奏：基频主导 + 轻二三次谐波 + 吹气噪声 + 相位积分颤音 + portamento。"""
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
        glide = 2 ** (-0.75 / 12.0 * np.exp(-t / 0.14))
    vib_phase = 2 * np.pi * 4.2 * t + rng.random() * 6.28
    vib = 2 ** ((0.036 * np.cumsum(np.sin(vib_phase)) / SR) / 12.0)
    ph = 2 * np.pi * np.cumsum(freq * glide * vib) / SR
    body = (1.0 * np.sin(ph) + 0.24 * np.sin(2 * ph + 0.12)
            + 0.11 * np.sin(3 * ph + 0.25) + 0.04 * np.sin(4 * ph + 0.40))
    breath = _lowpass(rng.standard_normal(n), 3200.0) * 0.028
    body = _lowpass(body, 4800.0) + breath
    env = (1.0 - np.exp(-t / 0.055)) * np.exp(-0.38 * t / max(dur, 0.1))
    env *= np.minimum(1.0, (dur - t) / 0.24 + 0.12)
    env = np.clip(env, 0.0, 1.0)
    audio[s0:s1] += amp * env * body


def phase_glass_pad(audio, duration):
    """连续相位失真玻璃和声垫：cos(ωt + β sin(ω2 t))，三声部不可公度慢漂移，无触发点。"""
    n = len(audio)
    t = np.arange(n) / SR
    voices = [(0.0, -8.0, 0.011, 0.4, 0.052),
              (4.0,  3.0, 0.015, 2.1, 0.038),
              (2.0, 11.0, 0.009, 4.7, 0.030)]
    for deg0, detune, rate, phase, amp in voices:
        d = deg0 - 3.0 + 0.34 * np.sin(2 * np.pi * rate * t + phase)
        scale = np.asarray(SCALE, dtype=float)
        kk = np.floor(d).astype(int)
        semi = scale[kk % len(SCALE)] + 12 * (kk // len(SCALE))
        nxt = scale[(kk + 1) % len(SCALE)] + 12 * ((kk + 1) // len(SCALE))
        semi = semi + (d - kk) * (nxt - semi)
        f0 = PAD_ROOT * 2 ** (semi / 12.0) * 2 ** (detune / 1200.0)
        ph = 2 * np.pi * np.cumsum(f0) / SR
        mod = 2 * np.pi * np.cumsum(f0 * 0.41421356) / SR   # √2−1 不可公度
        sig = np.cos(ph + 0.34 * np.sin(mod)) + 0.19 * np.cos(2 * ph + 0.21 * np.sin(mod))
        swell = 0.42 + 0.36 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.014 * t + phase))
        audio += amp * swell * sig


def pizz_bass(audio, start, freq, amp):
    """极轻拨弦低音：每乐句一次，温暖托底。"""
    dur = 1.7
    n = int(dur * SR)
    s0 = int(start * SR)
    if s0 + n > len(audio):
        n = len(audio) - s0
    if n <= 0:
        return
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for h, g in zip((1, 2, 3.03, 4.09), (1.0, 0.26, 0.12, 0.04)):
        sig += g * np.sin(2 * np.pi * freq * h * t)
    sig *= np.exp(-2.7 * t)
    audio[s0:s0 + n] += sig * amp * 0.042


# 4 乐句 × 手写 G 多利亚度数旋律（级进为主，歌唱性收束）
PHRASES = [
    [0, 2, 3, 5, 3, 2, 0, 2, 3, 0],
    [5, 7, 9, 7, 5, 3, 2, 3, 0, 0],
    [7, 9, 10, 9, 7, 5, 3, 5, 3, 2],
    [3, 2, 0, 2, 3, 5, 3, 2, 0, 0],
]


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    audio = np.zeros(int(duration * SR))

    phase_glass_pad(audio, duration)

    t = 0.60
    k = 0
    for pi, phrase in enumerate(PHRASES):
        for j, deg in enumerate(phrase):
            if t >= duration - 0.5:
                break
            f0 = pitch(deg, octave=0)
            # 收敛数列剩余误差 1/(m+1) 决定间隔，逐乐句向 1 收紧
            m = k + 1
            gap = BEAT * (1.02 + 0.62 / (m + 1.0))
            accent = (k % 27 == 0) or (abs((t % GROUP) - 0.0) < gap)
            whistle_note(audio, t, f0, gap * 3.4, 0.108 if accent else 0.084,
                         rng, first=(j == 0))
            if j % 4 == 3:
                whistle_note(audio, t + gap * 0.5, f0, gap * 2.0, 0.028, rng)
            k += 1
            t += gap
        if t < duration - 0.5:
            pizz_bass(audio, t, pitch(phrase[0] - 7, octave=0), 0.9)
        t += 0.46

    for deg, beats in [(7, 1.2), (5, 1.2), (3, 1.2), (0, 1.8)]:
        dt = beats * BEAT * 1.12
        if t + dt > duration - 0.5:
            break
        whistle_note(audio, t, pitch(deg, octave=0), dt * 2.6, 0.075, rng)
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
    print(f"配乐已生成: {path} ({duration:.1f}s, G 多利亚, 锡笛歌唱性版)")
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "ei_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "equivalent_infinitesimals_final.mp4"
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
