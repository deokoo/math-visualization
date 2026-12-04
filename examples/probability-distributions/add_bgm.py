#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""概率分布图鉴 配乐 ——「WAVEGOL-GDorian」

三要素与库内旧片均不同：
  - 调性：G 多利亚（G A B♭ C D E F，含特征大六度 E）/ G3=196.00
          （旧片只有 G Hijaz、G 利底亚、G 自然小调、G 混合利底亚）
  - 音色：波表变形 pad（正弦→锯齿→方波频谱在慢 LFO 下连续 morph + 三路微失谐）
          + 数字波导弓弦（stick-slip 摩擦谐波 + 弓压包络 + 慢颤音）
          + 水晶风铃（非谐波泛音 [1,2.76,5.41,8.93]，气流随机敲击）
  - 结构：Golomb 自描述序列（1,2,2,3,3,4,4,4,...）生成事件间隔与音级，
          113/8 分组重音，全程演进不循环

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
_CANDIDATES = [HERE / "ffmpeg.exe", _OLD / "manim_gaussian" / "ffmpeg.exe"]
FFMPEG = next((p for p in _CANDIDATES if p.exists()), None)
if FFMPEG is None:
    import imageio_ffmpeg
    FFMPEG = Path(imageio_ffmpeg.get_ffmpeg_exe())
BGM = HERE / "bgm.wav"

SR = 44100
ROOT = 196.00                            # G3
SCALE = [0, 2, 3, 5, 7, 9, 10]           # G Dorian
SEED = 1214
BEAT = 0.25
GROUP = 113.0 / 8.0 * BEAT               # 113/8 分组重音


def golomb(n):
    """Golomb 自描述序列 1,2,2,3,3,4,4,4,5,5,5,... (a(1)=1, a(k)=1+a(k-a(a(k-1))))"""
    h = [0] * (n + 2)
    h[1] = 1
    for i in range(2, n + 1):
        h[i] = 1 + h[i - h[h[i - 1]]]
    return np.array(h[1:n + 1], dtype=float)


GOL = golomb(512)


def pitch(deg):
    semi = SCALE[deg % len(SCALE)] + 12 * (deg // len(SCALE))
    return ROOT * 2 ** (semi / 12.0)


def events_of(duration):
    pos, idx, out = 0.16, 0, []
    while pos < duration - 0.8:
        g = GOL[idx % len(GOL)]
        gap = 0.10 + 0.028 * (int(g) % 7) + 0.011 * ((idx * 3) % 5)
        deg = (int(GOL[(idx * 5 + 2) % len(GOL)]) + idx) % 7
        accent = abs(pos / GROUP - round(pos / GROUP)) < 0.055
        out.append((pos, deg, accent, g))
        pos += gap
        idx += 1
    return out


def one_pole_lp(x, cutoff, dt=1.0 / SR):
    a = 1.0 - np.exp(-2.0 * np.pi * np.asarray(cutoff, dtype=float) * dt)
    y = np.zeros_like(x)
    acc = 0.0
    if a.ndim == 0:
        av = float(a)
        for i in range(len(x)):
            acc += av * (x[i] - acc)
            y[i] = acc
    else:
        for i in range(len(x)):
            acc += float(a[i]) * (x[i] - acc)
            y[i] = acc
    return y


def wavetable_pad(audio, start, f0, dur, amp, morph0):
    """波表变形 pad：正弦→锯齿→方波频谱随 morph 参数连续生长，三路微失谐。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    u = loc / dur
    env = (1.0 - np.exp(-loc / 0.55)) * np.exp(-0.42 * u)
    morph = morph0 + 0.45 * u + 0.12 * np.sin(2 * np.pi * 0.17 * loc + morph0)
    morph = np.clip(morph, 0.0, 1.0)
    tone = np.zeros_like(loc)
    for det in (-0.004, 0.0, 0.005):
        ph = 2 * np.pi * f0 * (1 + det) * loc
        s = np.zeros_like(loc)
        for k in range(1, 9):
            # morph=0 纯正弦；morph→1 逐次谐波按 1/k 增长（锯齿/方波感）
            w = (1.0 - morph) * (1.0 if k == 1 else 0.0) + morph / (k ** 1.15)
            s += w * np.sin(k * ph + 0.11 * k)
        tone += s
    tone /= 3.0
    cut = 900.0 + 1500.0 * morph
    body = one_pole_lp(tone, cut)
    audio[s0:s1] += amp * env * (0.55 * tone + 0.75 * body) / 1.3


def waveguide_string(audio, start, f0, dur, amp, rng):
    """数字波导弓弦：stick-slip 锯齿主音 + 弓压包络 + 慢颤音 + 谐波共鸣。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    u = loc / dur
    env = (1.0 - np.exp(-loc / 0.18)) * np.exp(-0.7 * u)
    vib = 1.0 + 0.0035 * np.sin(2 * np.pi * 4.6 * loc + 0.3)
    ph = 2 * np.pi * np.cumsum(f0 * vib) / SR
    # stick-slip: 锯齿波（ Helmholtz 运动近似）
    saw = 2.0 * (ph / (2 * np.pi) - np.floor(ph / (2 * np.pi) + 0.5))
    raw = np.zeros_like(loc)
    for k in range(1, 7):
        raw += np.sin(k * ph) / (k ** 0.9)
    bow = one_pole_lp(raw, 2300.0)
    scrape = one_pole_lp(rng.normal(size=len(loc)), 3200.0) * 0.06
    audio[s0:s1] += amp * env * (0.42 * bow + 0.30 * raw + scrape) / 1.2


def crystal_chime(audio, start, amp, rng):
    """水晶风铃：非谐波泛音 [1,2.76,5.41,8.93]，长衰减 + 气流敲击。"""
    dur = 1.7
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    f0 = 620.0 + 380.0 * rng.random()
    tone = np.zeros_like(loc)
    for ratio, a, dk in ((1.0, 1.0, 2.2), (2.76, 0.5, 3.1), (5.41, 0.28, 4.4), (8.93, 0.14, 5.6)):
        tone += a * np.sin(2 * np.pi * f0 * ratio * loc + 0.4 * ratio) * np.exp(-dk * loc)
    air = one_pole_lp(rng.normal(size=len(loc)), 5200.0) * np.exp(-loc * 40.0) * 0.12
    audio[s0:s1] += amp * (0.7 * tone + air)


def make_bgm(duration, path):
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(SEED)
    ev = events_of(duration)
    t = np.arange(n) / SR

    # 极缓慢演进底床：无理数比例漂移，无和弦表、不循环
    audio += 0.0055 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.021 * t + 0.7) ** 2) \
        * np.sin(2 * np.pi * ROOT / 2 * t)
    audio += 0.0028 * np.sin(2 * np.pi * ROOT * 1.61803399
                             * (1 + 0.0007 * np.sin(2 * np.pi * 0.016 * t)) * t)

    # 波表变形 pad：每个 113/8 分组起点一记长音，音级随 Golomb 漂移
    t_pos, k = 0.20, 0
    while t_pos < duration - 3.2:
        deg = int(GOL[(k * 11 + 5) % len(GOL)]) % 7
        wavetable_pad(audio, t_pos, pitch(deg) / 2.0,
                      3.0 + 0.7 * (int(GOL[(k * 3) % len(GOL)]) % 4),
                      0.078, 0.2 + 0.6 * ((k % 7) / 7.0))
        t_pos += GROUP * (1.0 + 0.24 * (int(GOL[(k * 5 + 1) % len(GOL)]) % 5))
        k += 1

    # 数字波导弓弦：每个 Golomb 事件一音，分组处加重音并移调
    for i, (pos, deg, accent, g) in enumerate(ev):
        shift = int(GOL[(i * 5 + 2) % len(GOL)]) % 7
        f0 = pitch(deg + shift) * (2.0 if i % 13 == 0 else 1.0)
        waveguide_string(audio, pos, f0,
                         1.0 + 0.35 * (int(g) % 4),
                         0.105 if accent else 0.072, rng)

    # 水晶风铃：分组重音 + 稀疏 Golomb subdivision
    t_pos = 0.05
    j = 0
    while t_pos < duration - 1.8:
        crystal_chime(audio, t_pos, 0.055 if j % 2 == 0 else 0.038, rng)
        t_pos += GROUP * 1.5
        j += 1
    for i, (pos, deg, accent, g) in enumerate(ev):
        if int(g) % 6 == 0:
            crystal_chime(audio, pos + 0.03, 0.032, rng)

    fade = np.ones(n)
    fi, fo = int(0.5 * SR), int(1.2 * SR)
    fade[:fi] = np.linspace(0.0, 1.0, fi)
    fade[-fo:] = np.linspace(1.0, 0.0, fo)
    audio = np.tanh(1.4 * audio * fade) / 1.4
    peak = np.max(np.abs(audio)) + 1e-12
    audio = 0.82 * audio / peak
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"配乐生成: {path}  ({duration:.2f}s, Golomb, G Dorian)")
    print(f"  Golomb(1..16) = {[int(v) for v in GOL[:16]]}")


def discover_old_bgms():
    """覆盖 bgm.wav / pde_bgm / plasma_bgm / chaos_bgm 等非标准命名；按内容 SHA256 排除自身副本。"""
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
    old = discover_old_bgms()
    for p in old:
        y = _load_mono(p)[::step]
        m = min(len(x), len(y))
        a, b = x[:m] - x[:m].mean(), y[:m] - y[:m].mean()
        cos = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
        worst = max(worst, abs(cos))
        print(f"  vs {p.parent.name}/{p.stem:24s}: {cos:+.4f}")
    print(f"  共检验 {len(old)} 部旧片，最大 |cos| = {worst:.4f} "
          f"→ {'通过 (<0.1)' if worst < 0.1 else '未通过'}")
    z = x - x.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[: len(z)]
    ac /= ac[0] + 1e-12
    lo, hi = int(0.4 * SR / step), len(ac) // 2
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "probability_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "probability_final.mp4"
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
