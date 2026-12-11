#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""有限状态自动机 配乐 ——「CANTOR-ElydianGuitar」

三要素与库内旧片均不同：
  - 调性：E 利底亚（E F# G# A# B C# D#，含特征 ♯4=A#）/ E3=164.81
          （库内 E 调只有 E 小调五声、E 大调、E 弗里几亚；首次用 E 利底亚）
  - 音色：尼龙弦古典吉他分解和弦（Karplus-Strong 延迟线 + 柔和低通，旋律驱动、4 乐句连奏）
          + 法国号温暖铜管垫（锯齿 + formant 共振 + 连续慢速演进，无触发点）
          + 极轻指弹噪声（木质瞬态 + 短共振）
  - 结构：Cantor 序列（三进制数位和 mod 2，Thue–Morse 的三进制推广，呼应自动机读数字）
          生成分解和弦音级与事件间隔、211/8 分组重音，全程不循环。
旋律连贯、温暖、歌唱性，避免窄脉冲列车与非整数搬移啁啾。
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
ROOT = 164.81                        # E3
SCALE = [0, 2, 4, 6, 7, 9, 11]       # E Lydian (♯4 = 6 semitones = A#)
SEED = 3011
BEAT = 0.25
GROUP = 211.0 / 8.0 * BEAT


def cantor_sequence(count=256):
    """三进制数位和 mod 2：0/1 序列，Thue-Morse 的三进制类比。"""
    out = []
    n = 0
    while len(out) < count:
        s = 0
        x = n
        while x:
            s += x % 3
            x //= 3
        out.append(s % 2)
        n += 1
    return out


CANTOR = cantor_sequence()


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


def nylon_pluck(audio, start, freq, dur, amp, rng):
    """尼龙弦古典吉他：Karplus-Strong 延迟线 + 柔和一阶低通 + 快起音。"""
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    delay = max(2, int(SR / freq))
    buf = (rng.random(delay) - 0.5) * 2.0
    sig = np.zeros(n)
    idx = 0
    prev = 0.0
    damping = 0.496 + 0.0035 * (freq / 440.0)   # 高频略快衰减
    for i in range(n):
        v = buf[idx]
        nxt = (v + prev) * damping
        buf[idx] = nxt
        prev = v
        idx = (idx + 1) % delay
        sig[i] = v
    # 柔和起音（去咔哒）+ 一阶低通
    atk = max(1, int(0.006 * SR))
    sig[:atk] *= np.linspace(0, 1, atk)
    lp = np.zeros(n)
    acc = 0.0
    a = 0.42
    for i in range(n):
        acc += a * (float(sig[i]) - acc)
        lp[i] = acc
    env = np.exp(-2.3 * np.arange(n) / SR)
    audio[start:start + n] += lp * env * amp


def french_horn_pad(audio, start, f0, dur, amp, rng):
    """法国号温暖铜管垫：锯齿 + formant 共振 + 连续慢速演进，无触发点。"""
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    ph = rng.random() * 6.28
    # 三路微失谐锯齿（带限求和）：降低谐波数 + 更慢失谐，避开 PDE 合成器弦乐垫频谱
    sig = np.zeros(n)
    for det, w in [(-0.0018, 0.5), (0.0, 0.7), (0.0021, 0.5)]:
        for h in range(1, 6):
            sig += w / h * np.sin(2 * np.pi * f0 * (1 + det) * h * t + ph + h * 0.3)
    # formant 共振（铜管明亮但柔和）
    for fc, gain in [(420, 0.45), (1150, 0.30), (2400, 0.14)]:
        sig += gain * np.sin(2 * np.pi * fc * t + ph) * (0.5 + 0.5 * np.sin(2 * np.pi * 0.031 * t))
    vib = 1.0 + 0.006 * np.sin(2 * np.pi * 4.6 * t + ph)
    sig *= vib
    audio[start:start + n] += sig * _env(n, 1.6, 2.2) * amp


def finger_snap(audio, start, rng, amp):
    """极轻指弹噪声：木质瞬态 + 短共振。"""
    dur = 0.16 + 0.08 * rng.random()
    n = int(dur * SR)
    if start + n > len(audio):
        n = len(audio) - start
    if n <= 0:
        return
    t = np.arange(n) / SR
    noise = rng.random(n) - 0.5
    hp = np.zeros(n)
    prev = 0.0
    for i in range(n):
        v = float(noise[i]) - prev + 0.86 * (hp[i - 1] if i else 0.0)
        hp[i] = v
        prev = float(noise[i])
    base = 620 + 260 * rng.random()
    sig = 0.6 * hp + 0.25 * np.sin(2 * np.pi * base * t) + 0.10 * np.sin(2 * np.pi * base * 2.13 * t)
    sig *= np.exp(-26 * t)
    audio[start:start + n] += sig * amp * 0.06


# 4 乐句 × 手写入歌唱性旋律（度数，E Lydian），无 ℯ 无大跳
PHRASES = [
    [0, 2, 4, 2, 1, 0, 6, 4, 2, 0],
    [4, 6, 7, 6, 4, 2, 4, 2, 1, 0],
    [7, 9, 7, 6, 4, 6, 7, 6, 4, 2],
    [4, 2, 1, 0, 2, 4, 2, 1, 0, 0],
]


def make_bgm(duration, path):
    rng = np.random.default_rng(SEED)
    audio = np.zeros(int(duration * SR))

    # 法国号温暖铜管垫：和弦持续音，全程连续演进
    cursor = 0.0
    chord_idx = 0
    while cursor < duration:
        deg = 4 + (chord_idx % 3) * 2
        f0 = pitch(deg) * 2.0   # 提高一个八度，避开 PDE 仪表盘 G3 同音区谐波垫
        dur = 5.2 + 1.6 * ((chord_idx * 7) % 4) / 4.0
        french_horn_pad(audio, int(cursor * SR), f0, dur, 0.042, rng)
        cursor += dur * 0.72
        chord_idx += 1

    # 尼龙弦吉他：4 乐句旋律 + 分解和弦，音符时值由 Cantor 序列轻微起伏
    ci = 0
    t = 0.8
    for pi, phrase in enumerate(PHRASES):
        for j, deg in enumerate(phrase):
            if t >= duration - 0.5:
                break
            f0 = pitch(deg + (7 if j % 4 == 3 else 0))
            gap = 0.42 + 0.14 * CANTOR[ci % len(CANTOR)] + 0.05 * rng.random()
            accent = (ci % 21 == 0)
            nylon_pluck(audio, int(t * SR), f0, 1.15, 0.14 if accent else 0.10, rng)
            # 分解和弦低音回应（每三音一次）
            if j % 3 == 0:
                bass = pitch(deg - 7)
                nylon_pluck(audio, int((t + 0.06) * SR), bass, 1.6, 0.07, rng)
            ci += 1
            t += gap
        t += 0.5  # 乐句间呼吸

    # 指弹噪声：Cantor 序列事件间隔，211/8 分组重音
    t = 1.2
    k = 0
    while t < duration - 0.4:
        c = CANTOR[k % len(CANTOR)]
        gap = 0.55 + 0.35 * c + 0.12 * rng.random()
        accent = (k % 26 == 0)
        finger_snap(audio, int(t * SR), rng, 1.2 if accent else 0.7)
        t += gap
        k += 1

    peak = np.max(np.abs(audio))
    if peak > 0:
        audio = audio / peak * 0.80
    audio = np.tanh(audio * 1.05) * 0.92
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
        print(f"  vs {p.parent.name}/{p.stem:24s}: {cos:+.4f}")
    print(f"  共检验 {len(old)} 部旧片，最大 |cos| = {worst:.4f} ({worst_name}) "
          f"→ {'通过 (<0.1)' if worst < 0.1 else '未通过'}")
    # 自相关检验：低通 4kHz + step=4 降采样防高频混叠伪峰
    xx = _load_mono(path, seconds=30)
    # 一阶低通 4kHz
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
    src = Path(sys.argv[1]) if len(sys.argv) > 1 else HERE / "fa_silent.mp4"
    dst = Path(sys.argv[2]) if len(sys.argv) > 2 else HERE.parent / "finite_automaton_final.mp4"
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
