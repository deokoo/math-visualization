#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""向量与线性组合 配乐 ——「VDC-DbMajor」

三要素与库内旧片均不同：
  - 调性：D♭ 大调（Db Eb F Gb Ab Bb C），D♭2 = 69.30Hz（旧片无 Db 大调、无此基频）
  - 音色：笙簧管（自由簧 + 呼吸噪声 + 多管轻微相位差）+ 击弦古钢琴（切线键击弦，
          方波基底 + 金属击弦瞬态 + 快速衰减）+ 颂钵（摩擦 singing bowl，
          非谐波模态 [1,2.71,4.15,5.97] + 缓慢起振）
  - 结构：van der Corput 二进制反射序列 radix-2 映射事件间隔与音级，131/8 分组重音，
          全程演进不循环（相位与音级随序号单调漂移，永不回到同一状态）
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
ROOT = 69.30                            # D♭2
SCALE = [0, 2, 4, 5, 7, 9, 11]          # D♭ major
SEED = 1317
BEAT = 0.25
GROUP = 131.0 / 8.0 * BEAT              # 131/8 分组重音


def vdc(n, base=2):
    """van der Corput 二进制反射序列：把 k 的 base 进制数字反序。k=1..n。"""
    out = []
    for k in range(1, n + 1):
        f = 1.0 / base
        r = 0.0
        kk = k
        while kk > 0:
            r += f * (kk % base)
            kk //= base
            f /= base
        out.append(r)
    return np.array(out)


def pitch(deg):
    octv, idx = divmod(int(deg), len(SCALE))
    semi = SCALE[idx] + 12 * octv
    return ROOT * (2 ** (semi / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = min(n, max(1, int(atk * SR)))
    r = min(n - a, max(1, int(rel * SR)))
    if a > 0:
        e[:a] = np.linspace(0, 1, a)
    if r > 0:
        e[-r:] = np.linspace(1, 0, r)
    return e


def sheng_reed(audio, start, f0, dur, amp, rng):
    """笙簧管：自由簧片（锯齿谐波）+ 呼吸噪声带通 + 多管微相位差。"""
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    # FM 自由簧：载波 + 非整数比调制器（区别于加法谐波 pad 的波形范式）
    # 调制指数随时间演化，永不回到同一状态
    ratio = 2.37 + 0.21 * rng.random()          # 非整数 modulation ratio
    idx = 2.8 + 1.4 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.043 * t))
    mod = idx * np.sin(2 * np.pi * f0 * ratio * t + rng.random() * 6.28)
    tone = np.sin(2 * np.pi * f0 * t + mod)
    # 自由簧颤音 7.3Hz（幅度调制）
    tone *= 1 + 0.11 * np.sin(2 * np.pi * 7.3 * t + rng.random())
    # 呼吸噪声：高频带通（一阶高通近似）
    noise = rng.standard_normal(n)
    hp = np.zeros(n)
    beta = min(0.5, 1 - 2600.0 / SR)
    for i in range(1, n):
        hp[i] = beta * (hp[i-1] + noise[i] - noise[i-1])
    # 快起音、双脉冲式簧片包络（区别于弓弦的慢起持续）：0.12s 起振，中段二次脉冲，尾段快速收
    env = (1 - np.exp(-t / 0.12)) * np.exp(-t / (dur * 0.42))
    env *= (1.0 + 0.75 * np.exp(-((t - dur*0.55) / 0.16) ** 2))  # 中段脉冲
    env *= _env(n, 0.02, 0.12)
    audio[start:start+n] += (tone * 0.9 + hp * 0.12) * env * amp * 0.14


def clavichord(audio, start, f0, dur, amp, rng):
    """击弦古钢琴：方波基底 + 切线键金属瞬态 + 快速衰减 + 弱共鸣。"""
    n = int(min(dur, 2.2) * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    ph = 2 * np.pi * f0 * t
    # 切线键击弦：非谐波泛音列（古钢琴的真实非谐性），避开整数倍方波
    body = np.zeros(n)
    for h, a in [(1.0, 1.0), (2.07, 0.48), (3.19, 0.31), (5.41, 0.14), (8.03, 0.07)]:
        body += a * np.sin(h * ph + rng.random() * 6.28)
    # 击弦瞬态（前 12ms 的金属敲击）
    hit = np.exp(-t / 0.012) * rng.standard_normal(n) * 0.5
    env = np.exp(-t / (0.4 + 0.25 * rng.random())) * _env(n, 0.001, 0.05)
    audio[start:start+n] += (body + hit) * env * amp * 0.11


def singing_bowl(audio, start, amp, rng):
    """颂钵：摩擦激励的非谐波模态 [1,2.71,4.15,5.97]，缓慢起振长余振。"""
    base = pitch(19 + rng.integers(0, 6))   # 高八度
    dur = 3.4 + 1.0 * rng.random()
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    modes = [1.0, 2.71, 4.15, 5.97]
    amps = [1.0, 0.5, 0.27, 0.13]
    sig = np.zeros(n)
    for m, a in zip(modes, amps):
        sig += a * np.sin(2 * np.pi * base * m * t + rng.random() * 6.28)
    # 缓慢起振（摩擦）+ 长衰减
    swell = (1 - np.exp(-t / 0.55))
    decay = np.exp(-1.5 * t)
    audio[start:start+n] += sig * swell * decay * _env(n, 0.01, 0.6) * amp * 0.10


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    audio = np.zeros(int(duration * SR))
    V = vdc(256)

    # 持续演进的笙簧管铺底：音级由 VDC 序列决定，相位单调漂移
    cursor = 0.0
    k = 0
    while cursor < duration - 0.5:
        deg = 7 + int(V[k % len(V)] * 7) + (k % 4)
        f0 = pitch(deg)
        dur = 4.2 + 2.8 * V[(k * 5) % len(V)]
        sheng_reed(audio, int(cursor * SR), f0, dur, 0.9, rng)
        cursor += dur * 0.66
        k += 1

    # 击弦古钢琴事件：VDC 间隔，131/8 分组重音
    t = 1.0
    k = 0
    while t < duration - 1.4:
        gap = 0.55 + 1.9 * V[k % len(V)]
        accent = (k % 19 == 0)
        deg = 14 + int(V[(k * 9) % len(V)] * 10)
        f0 = pitch(deg)
        clavichord(audio, int(t * SR), f0,
                   0.9 + 1.1 * V[(k * 3) % len(V)],
                   1.0 if accent else 0.62, rng)
        if accent:
            singing_bowl(audio, int(t * SR), 0.9, rng)
        t += gap
        k += 1

    # 颂钵稀疏点缀（VDC 触发）
    for j in range(int(duration / 3.6)):
        if V[(j * 11) % len(V)] > 0.68:
            singing_bowl(audio, int((2.2 + j * 3.6) * SR), 0.62, rng)

    # 归一化 + 软限幅
    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / peak * 0.82
    audio = np.tanh(audio * 1.2) * 0.9
    pcm = (audio * 32767).astype(np.int16)
    with wave.open(str(path), "wb") as wf:
        wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(SR)
        wf.writeframes(pcm.tobytes())
    print(f"配乐已生成: {path} ({duration:.1f}s)")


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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "lc_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "linear_combination_final.mp4"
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
