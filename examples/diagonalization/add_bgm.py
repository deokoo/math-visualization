#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""对角化 配乐 ——「MOSER-BDorianPulsar」

三要素与库内旧片均不同：
  - 调性：B 多利亚（B C# D E F# G# A，特征大六度 G#）/ B3=246.94
          （旧片 B 调只有洛克里亚、旋律小调、自然小调）
  - 音色：脉冲星合成（pulsar：窄占空比短脉冲列车，脉冲周期/占空比连续演进）
          + 频移铃（时变非整数搬移的啁啾，无谐波列）
          + 模态拨弦低音（非谐波模态 [1,2.37,4.19] 独立衰减）
  - 结构：Moser–de Bruijn 序列（base-4 只含 0/1 的数：0,1,4,5,16,17,...，
          呼应"谱分解"）生成事件间隔/音级/脉冲周期，199/8 分组重音，全程演进不循环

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
BGM = HERE / "bgm.wav"

SR = 44100
ROOT = 246.94                          # B3
SCALE = [0, 2, 3, 5, 7, 9, 10]         # B Dorian
SEED = 2101
BEAT = 0.25
GROUP = 199.0 / 8.0 * BEAT             # 199/8 分组重音


def moser_de_bruijn(n_terms=512):
    """base-4 只含数字 0/1 的数：0,1,4,5,16,17,20,21,64,..."""
    out = []
    k = 0
    while len(out) < n_terms:
        x, ok = k, True
        while x:
            if x % 4 not in (0, 1):
                ok = False
                break
            x //= 4
        if ok:
            out.append(k)
        k += 1
    return np.array(out, dtype=float)


MD = moser_de_bruijn(2048)


def pitch(deg):
    semi = SCALE[deg % len(SCALE)] + 12 * (deg // len(SCALE))
    return ROOT * 2 ** (semi / 12.0)


def events_of(duration):
    pos, idx, out = 0.18, 0, []
    while pos < duration - 0.9:
        m1 = MD[idx % len(MD)]
        gap = 0.105 + 0.021 * (m1 % 7) + 0.017 * ((idx * 11) % 5)
        deg = (int(MD[(idx * 7 + 3) % len(MD)]) // 4 + idx // 5) % 7
        accent = abs(pos / GROUP - round(pos / GROUP)) < 0.055
        duty = 0.07 + 0.10 * ((m1 % 5) / 4.0)       # 脉冲星占空比演进
        out.append((pos, deg, accent, duty))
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


def pulsar_note(audio, start, f0, dur, amp, duty, rng):
    """脉冲星：窄脉冲周期列车，脉冲宽度随占空比，周期随 f0 连续演进。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    env = (1.0 - np.exp(-loc / 0.03)) * np.exp(-2.4 * loc / dur)
    # 周期随 f0 缓慢下滑（脉冲星自转减速感），周期 = 1/f0
    phase = np.cumsum(f0 * (1.0 - 0.03 * loc / dur)) / SR
    pulse_phase = phase - np.floor(phase)
    pw = max(0.03, min(0.28, duty))
    # 短脉冲用 raised-cosine 窗，占空比决定谐波亮度
    win = np.where(pulse_phase < pw,
                   0.5 - 0.5 * np.cos(2 * np.pi * pulse_phase / pw), 0.0)
    tone = np.sin(2 * np.pi * phase)
    hiss = 0.04 * rng.normal(size=len(loc)) * win
    audio[s0:s1] += amp * env * (0.9 * tone * win / (pw + 0.05) + hiss)


def freqshift_bell(audio, start, f0, dur, amp, shift_ratio, rng):
    """频移铃：非整数搬移的时变啁啾，无谐波列、无周期和弦。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    env = (1.0 - np.exp(-loc / 0.012)) * np.exp(-3.1 * loc / dur)
    finst = f0 * (shift_ratio + 0.16 * (loc / dur))     # 搬移比缓慢上滑
    ph = 2 * np.pi * np.cumsum(finst) / SR
    body = np.sin(ph) + 0.28 * np.sin(2.31 * ph) + 0.11 * np.sin(3.87 * ph)
    breath = 0.02 * rng.normal(size=len(loc)) * np.exp(-loc * 18.0)
    audio[s0:s1] += amp * env * (body + breath)


def modal_pluck(audio, start, f0, dur, amp):
    """模态拨弦低音：非谐波模态 [1,2.37,4.19] 各自独立衰减。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    env = (1.0 - np.exp(-loc / 0.004)) * np.exp(-3.8 * loc / dur)
    tone = np.zeros_like(loc)
    for ratio, decay in ((1.0, 3.8), (2.37, 6.1), (4.19, 9.4)):
        tone += np.sin(2 * np.pi * f0 * ratio * loc + 0.3 * ratio) * np.exp(-decay * loc / dur)
    audio[s0:s1] += amp * env * tone


def make_bgm(duration, path):
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(SEED)
    ev = events_of(duration)

    # 不循环底床：两个不可公度慢漂移的脉冲星谐波，无和弦表
    t = np.arange(n) / SR
    bed = 0.0034 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.011 * t + 0.7) ** 2) \
        * np.sin(2 * np.pi * ROOT / 2 * (1 + 0.0006 * np.sin(2 * np.pi * 0.007 * t)) * t)
    bed += 0.0021 * np.sin(2 * np.pi * ROOT * 1.5 * (1 + 0.0009 * np.sin(2 * np.pi * 0.013 * t)) * t)
    audio += bed

    # 脉冲星主旋律：每个 Moser 事件一音，分组处加重并抬八度
    for i, (pos, deg, accent, duty) in enumerate(ev):
        shift = int(MD[(i * 13 + 5) % len(MD)]) // 16 % 2
        f0 = pitch(deg + shift) * (2.0 if accent and i % 11 == 0 else 1.0)
        pulsar_note(audio, pos, f0, 0.45 + 0.30 * (duty / 0.17),
                    0.115 if accent else 0.078, duty, rng)

    # 频移铃：分组重音处稀疏进入，搬移比由 Moser 序列决定
    for i, (pos, deg, accent, duty) in enumerate(ev):
        if accent:
            ratio = 1.37 + 0.35 * ((int(MD[(i * 17) % len(MD)]) // 4) % 5)
            freqshift_bell(audio, pos + 0.03, pitch(deg + 7), 2.6 + 0.5 * (duty / 0.17),
                           0.055, ratio, rng)

    # 模态拨弦低音：沿 Moser 序列不规则进入
    pos, k = 0.10, 0
    while pos < duration - 2.5:
        deg = (int(MD[(k * 19 + 2) % len(MD)]) // 4) % 7
        modal_pluck(audio, pos, pitch(deg) / 2, 1.2, 0.085)
        pos += GROUP * (0.85 + 0.30 * ((int(MD[(k * 5) % len(MD)]) % 7) / 6.0))
        k += 1

    fade = np.ones(n)
    fi, fo = int(0.4 * SR), int(1.4 * SR)
    fade[:fi] = np.linspace(0.0, 1.0, fi)
    fade[-fo:] = np.linspace(1.0, 0.0, fo)
    audio = np.tanh(1.35 * audio * fade) / 1.35
    peak = np.max(np.abs(audio)) + 1e-12
    audio = 0.82 * audio / peak
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes((audio * 32767).astype(np.int16).tobytes())
    print(f"配乐生成: {path}  ({duration:.2f}s, moser-de-bruijn, B Dorian)")
    print(f"  MD(0..15) = {[int(v) for v in MD[:16]]}")


def discover_old_bgms():
    """覆盖 bgm*.wav / pde_bgm / plasma_bgm / chaos_bgm；按内容 SHA256 排除自身副本。"""
    self_sha = hashlib.sha256(BGM.read_bytes()).hexdigest() if BGM.exists() else ""
    found = set()
    for pat in ("*/bgm*.wav", "*/*/bgm*.wav", "*/*/*bgm*.wav", "*/*/*/*bgm*.wav"):
        found.update(_ROOT.glob(pat))
    found.update(_OLD.glob("manim_*/*.wav"))
    kept = set()
    for p in found:
        if p.exists() and hashlib.sha256(p.read_bytes()).hexdigest() != self_sha:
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
    # 自相关前低通 + 降采样，避免高频混叠伪峰
    xl = one_pole_lp(x, 4000.0 / step)
    z = xl[::4] - xl[::4].mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[: len(z)]
    ac /= ac[0] + 1e-12
    lo, hi = int(0.4 * SR / step / 4), len(ac) // 2
    peak = float(np.max(ac[lo:hi]))
    print(f"  自身自相关峰（低通4k+step4，跳过 <0.4s）: {peak:.3f} "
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "diagonalization_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "diagonalization_final.mp4"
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
