#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""黎曼和成片配乐 ——「VDC-MusicBox-FSharp」

三要素与库内旧片均不同：
  - 调性：F# 自然大调（F# G# A# B C# D# E#，F#3=185.00）；旧片只有 F# 多利亚 / F# 自然小调
  - 音色：八音盒（纯正弦 + 非谐波泛音 [1,2.76,5.4] + 快速衰减）+ 弹拨低音吉他（拨弦包络）
          + 手指响板（短噪声脉冲 + 木腔共振）；三者均未用过
  - 结构：van der Corput 二进制反序低差异序列（呼应黎曼和均匀分点）生成事件间隔与音级，
          79/8 分组重音，全程持续演进不循环；seed=1203

用法：python add_bgm.py [input.mp4] [output.mp4]
"""
import re
import subprocess
import sys
import wave
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
_OLD = HERE.parent
_CANDIDATES = [HERE / "ffmpeg.exe", _OLD / "manim_gaussian" / "ffmpeg.exe"]
FFMPEG = next((p for p in _CANDIDATES if p.exists()), None)
if FFMPEG is None:
    import imageio_ffmpeg
    FFMPEG = Path(imageio_ffmpeg.get_ffmpeg_exe())
BGM = HERE / "bgm.wav"
LOGFILE = HERE / "bgm_run.log"
LOGS = []


def log(msg=""):
    print(msg)
    LOGS.append(str(msg))


def flush_log():
    LOGFILE.write_text("\n".join(LOGS) + "\n", encoding="utf-8")
    log(f"实测日志已写入: {LOGFILE}")


SR = 44100
ROOT = 185.00                            # F#3
SCALE = [0, 2, 4, 5, 7, 9, 11]           # F# 自然大调
SEED = 1203
BEAT = 0.218
GROUP = 79.0 / 8.0 * BEAT                # 79/8 分组重音


def pitch(deg):
    semi = SCALE[deg % len(SCALE)] + 12 * (deg // len(SCALE))
    return ROOT * 2 ** (semi / 12.0)


def vdc(n):
    """van der Corput 二进制 radical inverse，n=0 -> 0。"""
    n = int(n)
    if n <= 0:
        return 0.0
    result, denom = 0.0, 2.0
    while n > 0:
        result += (n & 1) / denom
        n >>= 1
        denom *= 2.0
    return result


def events_of(duration):
    """低差异事件流：间隔与音级都来自 vdc；返回 (pos, deg, accent)。"""
    pos, idx, out = 0.14, 1, []
    while pos < duration - 0.8:
        u = vdc(idx)
        gap = 0.105 + 0.155 * u + 0.035 * vdc(idx * 5 + 1)
        deg = int(vdc(idx * 11 + 3) * 7) % 7
        accent = abs(pos / GROUP - round(pos / GROUP)) < 0.075
        out.append((pos, deg, accent))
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


def musicbox_note(audio, start, f0, dur, amp, rng):
    """八音盒：正弦基音 + 非谐波 [1,2.76,5.4] + 快衰减。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    u = loc / dur
    env = (1.0 - np.exp(-loc / 0.0025)) * np.exp(-6.4 * u)
    det = 1.0 + 0.0008 * np.sin(2 * np.pi * 6.2 * loc + 0.4)
    ph = 2 * np.pi * np.cumsum(f0 * det) / SR
    tone = (np.sin(ph) + 0.26 * np.sin(2.76 * ph + 0.3)
            + 0.11 * np.sin(5.4 * ph + 0.8))
    tick = np.exp(-loc * 420.0) * rng.normal(size=len(loc)) * 0.035
    audio[s0:s1] += amp * env * (tone + tick) / 1.35


def bass_pluck(audio, start, f0, dur, amp, rng):
    """弹拨低音吉他：拨弦瞬态 + 谐波衰减 + 轻微下滑。"""
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    u = loc / dur
    env = (1.0 - np.exp(-loc / 0.006)) * np.exp(-2.9 * u)
    slide = 1.0 - 0.006 * np.exp(-loc * 24.0)
    ph = 2 * np.pi * np.cumsum(f0 * slide) / SR
    tone = sum(np.sin(k * ph + 0.25 * k) / k ** 1.15 for k in range(1, 6))
    pick = rng.normal(size=len(loc)) * np.exp(-loc * 190.0) * 0.10
    audio[s0:s1] += amp * env * (0.72 * tone + pick) / 1.7


def castanet(audio, start, amp, rng):
    """手指响板：两片木壳的极短噪声脉冲 + 木腔共振。"""
    dur = 0.075
    s0, s1 = int(start * SR), min(int((start + dur) * SR), len(audio))
    if s1 <= s0:
        return
    loc = np.arange(s1 - s0) / SR
    burst = np.zeros_like(loc)
    for off in (0.0, 0.009):
        m = (loc >= off) & (loc < off + 0.006)
        if m.any():
            burst[m] += rng.normal(size=int(m.sum()))
    body = one_pole_lp(burst, 2400.0) + 0.45 * np.sin(2 * np.pi * 2850 * loc) * np.exp(-loc * 55)
    audio[s0:s1] += amp * body * np.exp(-loc * 42.0) / 2.2


def make_bgm(duration, path):
    n = int(SR * duration)
    audio = np.zeros(n, dtype=np.float64)
    rng = np.random.default_rng(SEED)
    ev = events_of(duration)

    # 极缓慢演进的底床：F# 与上方五度，无理数比例漂移，无循环
    t = np.arange(n) / SR
    audio += 0.0052 * (0.6 + 0.4 * np.sin(2 * np.pi * 0.031 * t + 0.6) ** 2) \
        * np.sin(2 * np.pi * ROOT / 2 * t)
    audio += 0.0028 * np.sin(2 * np.pi * ROOT * 1.5
                             * (1 + 0.0007 * np.sin(2 * np.pi * 0.019 * t)) * t)

    # 八音盒：每个 vdc 事件一个音，分组处高八度点缀
    for i, (pos, deg, accent) in enumerate(ev):
        shift = int(vdc(i * 13 + 5) * 7) % 7
        f0 = pitch(deg + shift) * (2.0 if accent and i % 3 == 0 else 1.0)
        musicbox_note(audio, pos, f0,
                      0.62 + 0.34 * vdc(i * 7 + 2),
                      0.112 if accent else 0.080, rng)

    # 弹拨低音：每 4 个事件落一个，跟随 vdc 音级，低八度
    for i in range(0, len(ev), 4):
        pos, deg, accent = ev[i]
        bass_pluck(audio, pos, pitch(deg) / 2.0,
                   0.78 + 0.30 * vdc(i * 3 + 1), 0.082 if accent else 0.060, rng)

    # 响板：每个事件后半拍轻击，分组重音加亮
    for i, (pos, deg, accent) in enumerate(ev):
        castanet(audio, pos + 0.055 + 0.02 * vdc(i * 17 + 1),
                 0.085 if accent else 0.038, rng)

    # 收尾与软限幅
    fade = np.ones(n)
    fi, fo = int(0.5 * SR), int(1.0 * SR)
    fade[:fi] = np.linspace(0.0, 1.0, fi)
    fade[-fo:] = np.linspace(1.0, 0.0, fo)
    audio = np.tanh(1.45 * audio * fade) / 1.45
    peak = np.max(np.abs(audio)) + 1e-12
    audio = 0.82 * audio / peak
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    log(f"配乐生成: {path}  ({duration:.2f}s, van der Corput, F# major, {len(ev)} events)")


_BASE = Path("C:/Users/admin/WorkBuddy")


def discover_old_bgms():
    found = set()
    for d in _BASE.glob("**/*bgm*.wav"):
        found.add(d)
    for d in _BASE.glob("**/bgm.wav"):
        found.add(d)
    found.discard(BGM)
    return sorted(found)


def _load_mono(path):
    with wave.open(str(path), "rb") as wf:
        raw = wf.readframes(wf.getnframes())
    return np.frombuffer(raw, dtype=np.int16).astype(np.float64) / 32768.0


def verify(path):
    step = 8
    x = _load_mono(path)[::step]
    log("\n[配乐差异检验]")
    worst = 0.0
    old = discover_old_bgms()
    for p in old:
        try:
            y = _load_mono(p)[::step]
        except Exception as exc:
            log(f"  vs {p.name}: 跳过（{exc}）")
            continue
        m = min(len(x), len(y))
        a, b = x[:m] - x[:m].mean(), y[:m] - y[:m].mean()
        cos = float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))
        worst = max(worst, abs(cos))
        log(f"  vs {p.parent.name}/{p.stem:24s}: {cos:+.4f}")
    log(f"  共检验 {len(old)} 部旧片，最大 |cos| = {worst:.4f} "
        f"→ {'通过 (<0.1)' if worst < 0.1 else '未通过'}")
    z = x - x.mean()
    ac = np.fft.irfft(np.abs(np.fft.rfft(z)) ** 2)[: len(z)]
    ac /= ac[0] + 1e-12
    lo, hi = int(0.4 * SR / step), len(ac) // 2
    peak = float(np.max(ac[lo:hi]))
    log(f"  自身自相关峰（跳过 <0.4s）: {peak:.4f} "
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else \
        HERE / "media/videos/riemann_scene/1350p30/Riemann.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "riemann_sum_final.mp4"
    if not src.exists():
        raise SystemExit(f"找不到输入视频: {src}")
    dur = get_duration(src)
    log(f"视频时长: {dur:.2f}s")
    make_bgm(dur, BGM)
    worst, peak = verify(BGM)
    assert worst < 0.1 and peak < 0.8, "配乐差异或无循环检验未通过"
    cmd = [str(FFMPEG), "-y", "-loglevel", "error",
           "-i", str(src), "-i", str(BGM),
           "-map", "0:v:0", "-map", "1:a:0",
           "-c:v", "copy", "-c:a", "aac", "-b:a", "192k", "-shortest", str(dst)]
    subprocess.run(cmd, check=True)
    log(f"完成: {dst} ({dst.stat().st_size / 1024 / 1024:.1f} MB)")
    flush_log()


if __name__ == "__main__":
    main()
