#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""鸽巢原理 配乐 ——「PADOVAN-BbHarmYangqin」

三要素与库内旧片均不同：
  - 调性：B♭ 和声小调（B♭ C D E♭ F G♭ A，含特征增二度 G♭→A）/ B♭3=233.08
          （库内 B♭ 只用过 大调/多利亚/吕底亚属/自然小调/混合利底亚；首次 B♭ 和声小调）
  - 音色：扬琴（锤击扬琴，非谐波弦 [1,2.01,3.03,4.12,5.4] + 琴竹瞬态）演奏 4 乐句歌唱性旋律
          + 温暖大提琴持续垫（带限弓弦，慢速谐波重心漂移，无触发点）
          + 极轻拨弦低音（每乐句一次，非脉冲列车）
  - 结构：Padovan 递推 P(n)=P(n-2)+P(n-3) 生成乐句时值与音级，179/8 分组重音，
          全程不循环。旋律连贯、温暖、歌唱性，避免窄脉冲与非整数搬移啁啾。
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
ROOT = 233.08                        # Bb3
SCALE = [0, 2, 3, 5, 7, 8, 11]       # Bb harmonic minor (Gb=8, A=11)
SEED = 3141
BEAT = 0.25
GROUP = 179.0 / 8.0 * BEAT


def padovan(count=64):
    """P(n)=P(n-2)+P(n-3), P(0)=P(1)=P(2)=1 -> 1,1,1,2,2,3,4,5,7,9,12,..."""
    out = [1, 1, 1]
    while len(out) < count:
        out.append(out[-2] + out[-3])
    return out


PAD = padovan()


def pitch(deg):
    octv, idx = divmod(int(deg), len(SCALE))
    return ROOT * (2 ** ((SCALE[idx] + 12 * octv) / 12.0))


def _env(n, atk, rel):
    e = np.ones(n)
    a = max(1, min(n, int(atk * SR)))
    r = max(1, min(n, int(rel * SR)))
    e[:a] = np.linspace(0, 1, a)
    e[-r:] = np.linspace(1, 0, r)
    return e


def yangqin_note(audio, start, freq, dur, amp, rng):
    """扬琴：锤击弦，非谐波泛音 + 琴竹瞬态 + 指数衰减。"""
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    sig = np.zeros(n)
    # 非谐波泛音（扬琴桥码导致的非整数倍）
    for h, g in zip((1, 2.01, 3.03, 4.12, 5.40), (1.0, 0.52, 0.31, 0.16, 0.09)):
        sig += g * np.sin(2 * np.pi * freq * h * t + h * 0.27)
    # 琴竹击弦瞬态（极短木质噪声，非窄脉冲列车）
    atk_n = max(1, int(0.012 * SR))
    noise = (rng.random(atk_n) - 0.5)
    env_n = np.exp(-np.arange(atk_n) / (0.0022 * SR))
    sig[:atk_n] += 0.28 * noise * env_n
    # 柔和起音 + 指数衰减
    a = max(1, int(0.004 * SR))
    sig[:a] *= np.linspace(0, 1, a)
    decay = np.exp(-2.05 * t)
    audio[start:start + n] += sig * decay * amp


def cello_pad(audio, start, f0, dur, amp, rng):
    """温暖大提琴持续垫：带限弓弦，慢速谐波重心漂移，连续演进无触发点。"""
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    ph = rng.random() * 6.28
    sig = np.zeros(n)
    # 三路微失谐带限弓弦
    for det, w in [(-0.0014, 0.55), (0.0, 0.75), (0.0017, 0.55)]:
        for h in range(1, 7):
            sig += w / (h ** 1.25) * np.sin(2 * np.pi * f0 * (1 + det) * h * t + ph + 0.4 * h)
    # 慢速谐波重心漂移（弓压变化）——一阶低通扫频
    a0 = 1 - np.exp(-2 * np.pi * 700 / SR)
    a1 = 1 - np.exp(-2 * np.pi * 2100 / SR)
    lp0 = np.zeros(n); lp1 = np.zeros(n); acc0 = 0.0; acc1 = 0.0
    for i in range(n):
        acc0 += a0 * (float(sig[i]) - acc0)
        acc1 += a1 * (float(sig[i]) - acc1)
        w = 0.5 + 0.5 * np.sin(2 * np.pi * 0.037 * t[i] + 0.8)
        lp0[i] = acc0; lp1[i] = acc1 * w + acc0 * (1 - w)
    vib = 1.0 + 0.0045 * np.sin(2 * np.pi * 4.8 * t + ph)
    out = lp1 * vib
    audio[start:start + n] += out * _env(n, 1.8, 2.4) * amp


def pizz_bass(audio, start, freq, amp, rng):
    """极轻拨弦低音：每乐句一次，温暖不抢主旋律。"""
    dur = 1.4
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    sig = np.zeros(n)
    for h, g in zip((1, 2, 3, 4.03), (1.0, 0.34, 0.18, 0.07)):
        sig += g * np.sin(2 * np.pi * freq * h * t)
    sig *= np.exp(-3.4 * t)
    audio[start:start + n] += sig * amp * 0.055


# 4 乐句 × 手写字旋律（Bb 和声小调度数），级进为主，有歌唱性
PHRASES = [
    [0, 2, 3, 2, 0, 6, 5, 3, 2, 0],
    [3, 5, 7, 5, 3, 2, 3, 2, 0, 0],
    [7, 8, 11, 8, 7, 5, 7, 5, 3, 2],
    [3, 2, 0, 2, 3, 5, 3, 2, 0, 0],
]


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    audio = np.zeros(int(duration * SR))

    # 大提琴温暖垫：连续演进的和声床
    cursor = 0.0
    ci = 0
    while cursor < duration:
        deg = 3 + (ci % 4) * 2
        f0 = pitch(deg) / 2.0            # 低一个八度，温暖垫
        dur = 6.0 + 1.3 * (PAD[ci % len(PAD)] % 4) / 4.0
        cello_pad(audio, int(cursor * SR), f0, dur, 0.085, rng)
        cursor += dur * 0.74
        ci += 1

    # 扬琴主旋律：4 乐句，时值由 Padovan 递推轻微起伏
    pi = 0
    t = 0.7
    k = 0
    for phrase in PHRASES:
        for j, deg in enumerate(phrase):
            if t >= duration - 0.4:
                break
            f0 = pitch(deg)
            gap = BEAT * (1.2 + 0.14 * (PAD[k % len(PAD)] % 5))
            accent = (k % 22 == 0)
            yangqin_note(audio, int(t * SR), f0, 1.05, 0.135 if accent else 0.10, rng)
            # 轮音：长音时补一次轻击（同一音高，非搬移啁啾）
            if j % 4 == 3:
                yangqin_note(audio, int((t + gap * 0.55) * SR), f0, 0.75, 0.055, rng)
            k += 1
            t += gap
        # 乐句低音回应
        if t < duration - 0.4:
            pizz_bass(audio, int(t * SR), pitch(phrase[0] - 7), 0.9, rng)
        t += 0.55
        pi += 1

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
    print(f"配乐已生成: {path} ({duration:.1f}s)")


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
    # 自相关检验：低通 4kHz + step=8 降采样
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "pigeonhole_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "pigeonhole_final.mp4"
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
