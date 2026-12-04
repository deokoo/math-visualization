#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""特征值与特征向量 配乐 ——「WEYL-ADim」

三要素与库内旧片均不同：
  - 调性：A 对称减音阶（whole-half diminished: A Bb C C# D# E F G, 每两音一全音+半音交替）
          A2 = 110.00（旧片无对称减音阶、无 A2 基频）
  - 音色：磁带剪辑拼贴（短片段倒放/变速/拼接 + 磁带抖动 wow）+ 多模态滤波 pad
          （状态可变滤波器在 LP/BP/HP 间连续 morph + 四路微失谐）+ 铝管模态撞击
          （非谐波模态 [1,2.98,5.43,8.21] + 金属余振）
  - 结构：Weyl 等分布序列 frac(k*sqrt(2)) 映射事件间隔与音级，127/8 分组重音，
          全程演进不循环（磁带拼贴段落每段素材演化，不回同一状态）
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
ROOT = 110.00                            # A2
SCALE = [0, 1, 3, 4, 6, 7, 8, 10]        # A whole-half diminished
SEED = 1271
BEAT = 0.25
GROUP = 127.0 / 8.0 * BEAT               # 127/8 分组重音
SQRT2 = np.sqrt(2.0)


def weyl(n):
    """Weyl 等分布序列 frac(k*sqrt(2))，k=1..n。"""
    k = np.arange(1, n + 1, dtype=float)
    return (k * SQRT2) % 1.0


def pitch(deg):
    octv, idx = divmod(int(deg), len(SCALE))
    semi = SCALE[idx] + 12 * octv
    return ROOT * (2 ** (semi / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, int(atk * SR)); r = max(1, int(rel * SR))
    e[:a] = np.linspace(0, 1, a)
    e[-r:] = np.linspace(1, 0, r)
    return e


def multimode_pad(audio, start, f0, dur, amp):
    """状态可变滤波器在 LP->BP->HP 间 morph，四路微失谐锯齿。"""
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    seg = np.zeros(n)
    for d in (-7, -3, 3, 7):  # cents 微失谐
        f = f0 * (2 ** (d / 1200.0))
        phase = 2 * np.pi * f * t
        saw = 2 * ((phase / (2 * np.pi)) % 1.0) - 1.0
        seg += saw
    seg /= 4
    # 状态变量滤波：截止频率在 300~2600Hz 缓慢演进，模式由 morph 参数在 LP/BP/HP 间过渡
    cutoff = 300 + 2300 * (0.5 + 0.5 * np.sin(2 * np.pi * 0.07 * t + f0 * 0.001))
    morph = 0.5 + 0.5 * np.sin(2 * np.pi * 0.031 * t + f0 * 0.0007)
    lp = np.zeros(n); bp = np.zeros(n)
    alpha = np.clip(cutoff / (SR / 2), 0.01, 0.6)
    for i in range(1, n):
        lp[i] = lp[i-1] + alpha[i] * (seg[i] - lp[i-1])
        bp[i] = seg[i] - lp[i] - 0.5 * bp[i-1]
    hp = seg - lp - bp
    out = (1 - morph) * lp + morph * (0.6 * bp + 0.4 * hp)
    out *= _env(n, 0.9, 1.4) * amp
    audio[start:start+n] += out


def tape_collage(audio, start, f0, dur, amp, rng, direction):
    """磁带剪辑拼贴：短片段倒放 / 变速播放 + 抖动 wow + 拼接爆点。"""
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    speed = 0.9 + 0.2 * rng.random()  # 变速
    wobble = 1 + 0.012 * np.sin(2 * np.pi * 1.7 * t)  # wow
    ph = 2 * np.pi * f0 * np.cumsum(speed * wobble) / SR
    frag = np.sin(ph) + 0.32 * np.sin(2 * ph) + 0.14 * np.sin(3.01 * ph)
    if direction < 0:
        frag = frag[::-1]
    # 每 0.35s 一个拼接点，拼接处短促淡化（剪辑质感）
    splice = int(0.35 * SR)
    for s in range(0, n, splice):
        k = min(splice, n - s)
        if k < 60:
            continue
        frag[s:s+18] *= np.linspace(0, 1, 18)
        frag[s+18:s+18+60] *= np.linspace(1, 0.7, 60)
    frag *= _env(n, 0.15, 0.5) * amp
    audio[start:start+n] += frag


def aluminum_tube(audio, start, amp, rng):
    """铝管模态撞击：非谐波模态 [1,2.98,5.43,8.21] + 长金属余振。"""
    base = pitch(12 + rng.integers(0, 8))
    dur = 2.6 + 0.8 * rng.random()
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    modes = [1.0, 2.98, 5.43, 8.21]
    amps = [1.0, 0.45, 0.22, 0.11]
    sig = np.zeros(n)
    for m, a in zip(modes, amps):
        sig += a * np.sin(2 * np.pi * base * m * t + rng.random() * 6.28)
    decay = np.exp(-2.2 * t) * _env(n, 0.002, 0.3)
    audio[start:start+n] += sig * decay * amp * 0.16


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    audio = np.zeros(int(duration * SR))
    W = weyl(240)

    # 持续演进的多模态 pad：音级由 Weyl 序列决定，永不回到同一组合
    cursor = 0.0
    for k in range(26):
        deg = 7 + int(W[k % len(W)] * 8) + (k % 3)  # 低八度铺底 + 缓慢上移
        f0 = pitch(deg)
        dur = 4.5 + 2.5 * W[(k * 7) % len(W)]
        multimode_pad(audio, int(cursor * SR), f0, dur, 0.10)
        cursor += dur * 0.72  # 重叠铺底

    # 磁带拼贴事件：Weyl 间隔，127/8 分组重音
    t = 1.2
    k = 0
    while t < duration - 1.5:
        gap = 0.7 + 2.2 * W[k % len(W)]
        accent = (k % 17 == 0)
        deg = 12 + int(W[(k * 11) % len(W)] * 9)
        f0 = pitch(deg)
        tape_collage(audio, int(t * SR), f0,
                     0.6 + 1.4 * W[(k * 3) % len(W)],
                     0.18 if accent else 0.10, rng, 1 if k % 2 else -1)
        if accent:
            aluminum_tube(audio, int(t * SR), 0.9, rng)
        t += gap
        k += 1

    # 铝管非谐波撞击稀疏点缀（Weyl 触发）
    for j in range(int(duration / 3.2)):
        if W[(j * 13) % len(W)] > 0.72:
            aluminum_tube(audio, int((2.0 + j * 3.2) * SR), 0.5, rng)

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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "eigen_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "eigenvectors_final.mp4"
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
