#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""命题逻辑与真值表 配乐 ——「TRUTHTABLE-CDorianHarp」（抒情旋律版）

三要素与库内旧片均不同：
  - 调性：C 多利亚（C D E♭ F G A B♭，特征大六度 A）/ 主旋律 C4=261.63
          库内 C 调已用自然小调、利底亚、全音阶、弗里几亚，首次用 C 多利亚。
  - 音色：竖琴指腹连奏旋律（Karplus-Strong 柔化延迟线 + 踏板延音 + 指腹低通）
          + 三声部缓慢滑移三角波暖垫（不可公度速率沿音阶连续滑音、无触发点）
          + 极轻拨弦低音
  - 结构：5 位真值表按「真值个数分层排序」的权重序列（2^5=32 个布尔函数）
          驱动音符时值与乐句加花，401/8 分组重音；呼应真值表主题，全程不循环。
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
ROOT = 261.63                       # C4
SCALE = [0, 2, 3, 5, 7, 9, 10]      # C 多利亚
SEED = 40107
BEAT = 0.25
GROUP = 401.0 / 8.0 * BEAT

# 5 位真值表按 1 的个数分层排序（0..5 个真值），共 32 项，单遍使用不循环
def truth_weight_sequence(nbits=5):
    pats = list(range(1 << nbits))
    pats.sort(key=lambda v: (int(v).bit_count(), v))
    return [int(v).bit_count() for v in pats]


TW = truth_weight_sequence(5)
DUR_MAP = {w: 0.29 + 0.072 * w for w in range(6)}

# 手写 4 乐句歌唱性旋律（C 多利亚音级，连贯级进 + 少量六度跳进）
PHRASES = [
    [0, 2, 3, 4, 5, 4, 3, 2],
    [3, 4, 5, 6, 5, 4, 2, 1],
    [5, 6, 7, 6, 5, 4, 5, 3],
    [4, 3, 2, 1, 2, 0, 1, 0],
]
PAD_ROOTS = [130.81, 155.56, 196.00]        # C3 / Eb3 / G3
BASS_ROOTS = [65.41, 87.31, 98.00, 65.41]   # C2 / F2 / G2 / C2
PAD_DEG_DRIFT = [0.019, 0.031, 0.043]       # 三声部不可公度滑移速率


def pitch(deg, octave=0):
    octv, idx = divmod(int(deg), len(SCALE))
    semi = SCALE[idx] + 12 * (octv + octave)
    return ROOT * (2 ** (semi / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, min(n, int(atk * SR)))
    r = max(1, min(n, int(rel * SR)))
    e[:a] = np.linspace(0, 1, a) ** 1.2
    e[-r:] = np.linspace(1, 0, r) ** 1.3
    return e


def harp(audio, start, freq, dur, amp, rng):
    """竖琴指腹连奏：Karplus-Strong 延迟线 + 柔化低通 + 踏板延音。"""
    i0 = int(start * SR)
    n = min(int(dur * SR), len(audio) - i0)
    if n < 200:
        return
    period = max(8, int(round(SR / freq)))
    buf = rng.uniform(-1.0, 1.0, period)
    # 指腹触弦：初始激励做三次平滑，去掉尖锐甲片噪声
    for _ in range(3):
        buf = 0.25 * np.roll(buf, 1) + 0.5 * buf + 0.25 * np.roll(buf, -1)
    decay = 0.9965 - 0.0005 * min(1.0, freq / 600.0)
    out = np.zeros(n)
    p = 0
    for i in range(n):
        nxt = (p + 1) % period
        v = decay * (0.52 * buf[p] + 0.48 * buf[nxt])
        buf[p] = v
        out[i] = v
        p = nxt
    out /= np.max(np.abs(out)) + 1e-9
    # 轻微二次/三次泛音增加木质共鸣
    t = np.arange(n) / SR
    out = out + 0.08 * np.sin(2 * np.pi * 2 * freq * t) * np.exp(-t / 0.55)
    out = out + 0.03 * np.sin(2 * np.pi * 3 * freq * t) * np.exp(-t / 0.40)
    env = _env(n, 0.012, 0.24) * np.exp(-t / 3.4)
    audio[i0:i0 + n] += amp * env * out


def gliding_triangle_pad(audio, duration):
    """三声部慢滑移三角波暖垫：无触发点，连续相位积分，音级沿 C 多利亚缓慢漂移。"""
    n = len(audio)
    t = np.arange(n) / SR
    for voice, (base, rate) in enumerate(zip(PAD_ROOTS, PAD_DEG_DRIFT)):
        # 浮点音级微漂移（±0.35 音级），经半音插值成连续频率
        deg = 0.35 * np.sin(2 * np.pi * rate * t + voice * 1.7)
        semi_interp = np.interp(deg,
                                np.arange(-1, len(SCALE) + 2),
                                [SCALE[d % len(SCALE)] + 12 * (d // len(SCALE))
                                 for d in range(-1, len(SCALE) + 2)])
        f = base * (2 ** (semi_interp / 12.0))
        phase = 2 * np.pi * np.cumsum(f) / SR
        tri = (2 / np.pi) * np.arcsin(np.sin(phase))
        # 弱偶次谐波 + 慢速开合低通，形成温润的竖琴残响垫
        sig = tri + 0.10 * np.sin(2 * phase + 0.4 * voice) + 0.04 * np.sin(4 * phase)
        a = 1 - np.exp(-2 * np.pi * (900 + 360 * np.sin(2 * np.pi * (0.021 + 0.007 * voice) * t)) / SR)
        lp = np.zeros(n)
        acc = 0.0
        for i in range(n):
            acc += float(a[i]) * (float(sig[i]) - acc)
            lp[i] = acc
        breath = 0.74 + 0.26 * np.sin(2 * np.pi * (0.029 + 0.011 * voice) * t + voice * 1.3)
        amp = [0.050, 0.038, 0.030][voice]
        audio[:] += amp * breath * lp


def pluck_bass(audio, start, freq, amp):
    i0 = int(start * SR)
    n = min(int(1.4 * SR), len(audio) - i0)
    if n < 200:
        return
    t = np.arange(n) / SR
    sig = (2 / np.pi) * np.arcsin(np.sin(2 * np.pi * freq * t))
    sig += 0.12 * np.sin(4 * np.pi * freq * t + 0.3)
    env = np.exp(-t / 0.55) * np.minimum(1.0, t / 0.016)
    audio[i0:i0 + n] += amp * env * sig


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    n = int(duration * SR)
    audio = np.zeros(n)
    gliding_triangle_pad(audio, duration)

    flat = [d for ph in PHRASES for d in ph]
    raw = [DUR_MAP[TW[(i + (i // 8) * 3) % len(TW)]] for i in range(len(flat))]
    scale_t = (duration - 0.75) / sum(raw)
    durs = [d * scale_t for d in raw]

    t = 0.35
    k = 0
    for pi, ph in enumerate(PHRASES):
        pluck_bass(audio, t, BASS_ROOTS[pi], 0.068)
        for j, deg in enumerate(ph):
            # 真值权重轻微扰动音级，保持旋律连贯
            w = TW[(k + pi * 5) % len(TW)]
            micro = 0 if w in (0, 3, 5) else (1 if w == 4 else -1)
            d_use = max(0, min(7, deg + micro))
            f = pitch(d_use)
            dur = durs[k]
            accent = 1.0 + (0.08 if (k * BEAT) % GROUP < BEAT else 0.0)
            amp = (0.155 + 0.015 * (pi % 2)) * accent
            harp(audio, t, f, dur * 1.35, amp, rng)
            t += dur
            k += 1
        t += 0.22  # 乐句呼吸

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
    print(f"配乐已生成: {path} ({duration:.1f}s, C 多利亚, 竖琴抒情版)")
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "pl_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "propositional_logic_final.mp4"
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
