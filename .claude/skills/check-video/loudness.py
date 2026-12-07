"""動画の音量を測る(BS.1770の方式)。使い方: python3 -I loudness.py 動画
Mac標準の afconvert で48kHzのWAVにしてから計算する。インストールは不要。"""
import array, math, os, struct, subprocess, sys, tempfile


def read_wav(path):
    data = open(path, "rb").read()
    pos, channels, pcm = 12, 2, b""
    while pos + 8 <= len(data):
        cid, size = data[pos:pos + 4], struct.unpack("<I", data[pos + 4:pos + 8])[0]
        body = data[pos + 8:pos + 8 + size]
        if cid == b"fmt ":
            channels = struct.unpack("<H", body[2:4])[0]
        elif cid == b"data":
            pcm = body
        pos += 8 + size + (size & 1)
    samples = array.array("h")
    samples.frombytes(pcm[:len(pcm) // 2 * 2])
    return [samples[c::channels] for c in range(channels)]


def biquad(x, b, a):
    out = array.array("d", bytes(8 * len(x)))
    x1 = x2 = y1 = y2 = 0.0
    for i, v in enumerate(x):
        y = b[0] * v + b[1] * x1 + b[2] * x2 - a[0] * y1 - a[1] * y2
        out[i] = y
        x2, x1, y2, y1 = x1, v, y1, y
    return out


def lufs(power):
    return -0.691 + 10 * math.log10(power) if power > 0 else -120.0


def gated(blocks):
    blocks = [p for p in blocks if lufs(p) > -70]
    if not blocks:
        return -120.0
    limit = lufs(sum(blocks) / len(blocks)) - 10
    blocks = [p for p in blocks if lufs(p) > limit]
    return lufs(sum(blocks) / len(blocks))


with tempfile.TemporaryDirectory() as tmp:
    wav = os.path.join(tmp, "a.wav")
    subprocess.run(["afconvert", "-f", "WAVE", "-d", "LEI16@48000", sys.argv[1], wav], check=True)
    chans = read_wav(wav)

full = sum(1 for c in chans for v in c if v >= 32767 or v <= -32768)
filtered = []
for c in chans:
    x = array.array("d", (v / 32768 for v in c))
    x = biquad(x, (1.53512485958697, -2.69169618940638, 1.19839281085285), (-1.69065929318241, 0.73248077421585))
    filtered.append(biquad(x, (1.0, -2.0, 1.0), (-1.99004745483398, 0.99007225036621)))

rate, block, hop = 48000, 19200, 4800
n = len(filtered[0])


def power(start, end):
    return sum(sum(v * v for v in c[start:end]) / (end - start) for c in filtered)


blocks = [power(i, i + block) for i in range(0, n - block + 1, hop)]
print(f"全体: {gated(blocks):.1f} LUFS")
print(f"最初の10秒: {gated(blocks[:97]):.1f} LUFS")
print(f"音割れの可能性があるサンプル: {full}個")
print("1秒ごと(秒:LUFS): " + " ".join(
    f"{s // rate}:{lufs(power(s, min(s + rate, n))):.0f}" for s in range(0, n, rate)))
