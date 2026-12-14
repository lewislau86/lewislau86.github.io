"""《GGUF 量化内幕》附录 C · Datawhale / 张子辰，本站校订版。
https://github.com/datawhalechina/gguf-quant-internals (fb0e2be)
CC BY-NC-SA 4.0 https://creativecommons.org/licenses/by-nc-sa/4.0/
Python 3.9+，直接运行做小端示例自测。可选参数为可信的本地 GGUF 路径。
修订了元数据类型、数组长度、张量偏移、解码顺序及测试。三值格式只演示分组。
"""

# region float16
import struct

def f16_to_f32(b2: bytes) -> float:
    """2 字节 FP16 位模式 → float（小端）"""
    return struct.unpack('<e', b2)[0]

def f32_to_f16(x: float) -> bytes:
    """float → 2 字节 FP16 位模式（小端）"""
    return struct.pack('<e', x)

# 验证：1.0 的 FP16 位模式是 0x3C00
assert f16_to_f32(b'\x00\x3c') == 1.0
assert f32_to_f16(1.0) == b'\x00\x3c'
# endregion float16

# region reader
from dataclasses import dataclass, field

MAGIC = b'GGUF'

@dataclass
class GgufTensorInfo:
    name: str
    n_dims: int
    dims: list[int]
    ggml_type: int      # type id（见 facts-verified §1）
    offset: int         # 相对数据段起点的偏移
    n_elements: int

@dataclass
class GgufReader:
    version: int
    kv: dict[str, object] = field(default_factory=dict)
    tensors: list[GgufTensorInfo] = field(default_factory=list)
    data_offset: int = 0

    @classmethod
    def load(cls, path: str) -> 'GgufReader':
        with open(path, 'rb') as f:
            return cls.parse(f.read())

    @classmethod
    def parse(cls, buf: bytes) -> 'GgufReader':
        if buf[:4] != MAGIC:
            raise ValueError('not a GGUF file')
        version, tensor_count, kv_count = struct.unpack_from('<IQQ', buf, 4)
        if version not in (2, 3):
            raise ValueError(f'unsupported GGUF version {version}')

        r = cls(version=version)
        off = 4 + 4 + 8 + 8            # 越过 header

        # --- KV 数组 ---
        for _ in range(kv_count):
            klen = struct.unpack_from('<Q', buf, off)[0]; off += 8
            key  = buf[off:off+klen].decode('utf-8');      off += klen
            vtype = struct.unpack_from('<I', buf, off)[0]; off += 4
            if vtype == 9:                      # ARRAY
                r.kv[key], off = _read_array(buf, off)
            else:                                # 标量 / 字符串
                r.kv[key] = _read_value(buf, vtype, off)
                off += _value_size(buf, vtype, off)

        # --- tensor_infos 数组 ---
        for _ in range(tensor_count):
            nlen = struct.unpack_from('<Q', buf, off)[0]; off += 8
            name = buf[off:off+nlen].decode('utf-8');      off += nlen
            n_dims = struct.unpack_from('<I', buf, off)[0]; off += 4
            dims   = list(struct.unpack_from(f'<{n_dims}Q', buf, off)); off += 8 * n_dims
            ggml_type = struct.unpack_from('<I', buf, off)[0]; off += 4
            toff      = struct.unpack_from('<Q', buf, off)[0]; off += 8

            n_elements = 1
            for d in dims:
                n_elements *= d
            r.tensors.append(GgufTensorInfo(name, n_dims, dims, ggml_type, toff,
                                            n_elements))

        # --- 对齐到数据段起点 ---
        alignment = 32
        if 'general.alignment' in r.kv:
            alignment = int(r.kv['general.alignment'])
        if alignment < 1 or alignment % 8:
            raise ValueError('invalid alignment')
        pad = (alignment - (off % alignment)) % alignment
        r.data_offset = off + pad
        return r


# GGUF 元数据标量，字符串和数组分别用 8 和 9 标记。
SCALARS = {0:'B', 1:'b', 2:'H', 3:'h', 4:'I', 5:'i', 6:'f', 7:'?', 10:'Q', 11:'q', 12:'d'}


def _value_size(buf: bytes, vtype: int, off: int) -> int:
    if vtype == 8:
        return 8 + struct.unpack_from('<Q', buf, off)[0]
    return struct.calcsize('<' + SCALARS[vtype])


def _read_value(buf: bytes, vtype: int, off: int) -> object:
    if vtype == 8:
        end = off + _value_size(buf, vtype, off)
        if end > len(buf):
            raise ValueError('truncated string')
        return buf[off+8:end].decode('utf-8')
    return struct.unpack_from('<' + SCALARS[vtype], buf, off)[0]


def _read_array(buf: bytes, off: int) -> tuple[list, int]:
    item_type, n = struct.unpack_from('<IQ', buf, off)
    if item_type == 9:
        raise ValueError('nested arrays outside this example')
    out = []
    p = off + 12
    for _ in range(n):
        out.append(_read_value(buf, item_type, p))
        p += _value_size(buf, item_type, p)
    return out, p
# endregion reader

# region fixture
def build_mini_gguf() -> bytes:
    buf = bytearray()
    buf += MAGIC + struct.pack('<I', 3) + struct.pack('<QQ', 1, 1)   # v3, 1 张量, 1 KV
    # KV: test.arch = "llama"
    key = b'test.arch'
    buf += struct.pack('<Q', len(key)) + key
    buf += struct.pack('<I', 8)                          # STRING
    val = b'llama'
    buf += struct.pack('<Q', len(val)) + val
    # tensor_info: name="w", 1 维 dims=[4], F32(type 0), offset=0
    tn = b'w'
    buf += struct.pack('<Q', len(tn)) + tn
    buf += struct.pack('<I', 1) + struct.pack('<Q', 4)
    buf += struct.pack('<IQ', 0, 0)                      # type=F32, offset=0
    # 对齐到 32：数据段
    while len(buf) % 32 != 0:
        buf += b'\x00'
    buf += struct.pack('<4f', 1.0, 2.0, 3.0, 4.0)         # 4 个 F32
    return bytes(buf)

mini = build_mini_gguf()
r = GgufReader.parse(mini)
assert r.version == 3
assert r.kv['test.arch'] == 'llama'
assert r.tensors[0].name == 'w'
assert r.tensors[0].dims == [4]
assert r.tensors[0].ggml_type == 0          # F32
assert r.tensors[0].n_elements == 4
assert struct.unpack_from('<4f', mini, r.data_offset) == (1., 2., 3., 4.)
print('C.2 GGUF 解析器：断言全部通过')
# endregion fixture

# region formats
FORMAT_TABLE = {
    # 格式名: (块字节数, 块内权重数, bpw, type id)
    'Q4_0':    (18, 32,  4.5,    2),
    'Q4_K':    (144, 256, 4.5,   12),
    'Q6_K':    (210, 256, 6.5625, 14),
    'IQ1_S':   (50, 256, 1.5625, 19),
    'STQ1_0':  (42, 256, 1.3125, None),   # fork/PR，type id 未定
    'PTQ1_0':  (28, 128, 1.75,   None),   # fork/PR，type id 未定
}
# endregion formats

# region q4-0
def decode_q4_0(block: bytes, n: int) -> list[float]:
    assert len(block) == (n // 32) * 18
    out = []
    for i in range(0, len(block), 18):
        d  = f16_to_f32(block[i:i+2])
        qs = block[i+2:i+18]
        out.extend(d * ((b & 15) - 8) for b in qs)
        out.extend(d * ((b >> 4) - 8) for b in qs)
    assert len(out) == n
    return out

# 低半字节 15，高半字节 0，对应前后两组各 16 个权重。
blk = f32_to_f16(1.0) + bytes([0x0F]) * 16
assert decode_q4_0(blk, 32) == [7.] * 16 + [-8.] * 16
print('C.4 Q4_0：断言全部通过')
# endregion q4-0

# region q4-k
def get_scale_min_k4(j, scales):
    """第 7 章 get_scale_min_k4 的 Python 版；j = 子块索引 0..7"""
    if j < 4:
        sc = scales[j] & 63
        m  = scales[j + 4] & 63
    else:
        sc = (scales[j + 4] & 0x0F) | ((scales[j - 4] >> 6) << 4)
        m  = (scales[j + 4] >> 4) | ((scales[j] >> 6) << 4)
    return sc, m

def decode_q4_k(block: bytes, n: int) -> list[float]:
    assert len(block) == (n // 256) * 144
    out = []
    for i in range(0, len(block), 144):
        d    = f16_to_f32(block[i:i+2])
        dmin = f16_to_f32(block[i+2:i+4])
        scales = block[i+4:i+16]
        qs     = block[i+16:i+144]

        q_ptr = 0                            # 忠实源码 dequantize_row_q4_K 的 q 游标
        is_ = 0
        for j in range(0, 256, 64):          # 每 64 值 = 两个子块
            sc0, m0 = get_scale_min_k4(is_ + 0, scales)
            sc1, m1 = get_scale_min_k4(is_ + 1, scales)
            d1, m1v = d * sc0, dmin * m0
            d2, m2v = d * sc1, dmin * m1
            for l in range(32):
                out.append(d1 * (qs[q_ptr + l] & 0x0F) - m1v)   # 子块 is_ ：低 nibble
            for l in range(32):
                out.append(d2 * (qs[q_ptr + l] >> 4) - m2v)      # 子块 is_+1：高 nibble
            q_ptr += 32
            is_ += 2
    assert len(out) == n
    return out

# 手工字节验证：构造一个 d=1.0、dmin=1.0、scales 全 0、qs 全 0 的块
# 子块 0..7 的 sc=m=0 → y = 1*0*q - 1*0 = 0
blk = b'\x00\x3c' + b'\x00\x3c' + bytes(12) + bytes(128)
res = decode_q4_k(blk, 256)
assert all(v == 0.0 for v in res)
# 再验证 sc 生效：把子块 0 的尺度设为 1（scales[0] 低 6 位 = 1），
# 且让子块 0 的 qs[0] 低 nibble = 3 → y = 1*1*3 = 3
blk2 = bytearray(b'\x00\x3c' + b'\x00\x3c' + bytes(12) + bytes(128))
blk2[4] = 1                                    # scales[0] = 1 → 子块0 sc=1
blk2[16] = 0x03                                # qs[0] = 3 → 子块0 第1个值=3
res2 = decode_q4_k(bytes(blk2), 256)
assert res2[0] == 3.0
assert res2[32] == 0.0                         # 子块 1 仍是 0
print('C.5 Q4_K：断言全部通过')
# endregion q4-k

# region q6-k
def decode_q6_k(block: bytes, n: int) -> list[float]:
    assert n % 256 == 0 and len(block) == (n // 256) * 210
    out = []
    for i in range(0, len(block), 210):
        ql = block[i:i+128]
        qh = block[i+128:i+192]
        scales = struct.unpack_from('<16b', block, i+192)
        d = f16_to_f32(block[i+208:i+210])
        for seg in range(2):
            for group in range(4):
                for lane in range(32):
                    lo = ql[seg*64 + (group % 2)*32 + lane]
                    lo = (lo >> (4 * (group // 2))) & 15
                    hi = (qh[seg*32 + lane] >> (2 * group)) & 3
                    sc = scales[seg*8 + group*2 + lane//16]
                    out.append(d * sc * ((lo | (hi << 4)) - 32))
    return out

blk = bytearray(bytes(192) + bytes([1])*16 + f32_to_f16(1.0))
assert decode_q6_k(blk, 256) == [-32.] * 256
blk[128] = 3                 # 第一个码的高两位
blk[200] = 2                 # 后半段第一个子块的尺度
res = decode_q6_k(blk, 256)
assert res[0] == 16. and res[128] == -64.
print('C.6 Q6_K：断言全部通过')
# endregion q6-k

# region iq1-s
IQ1S_DELTA = 0.125

# 演示用的 iq1s_grid 前 4 项（与 ggml-common.h 一致），完整表需从源码导入
iq1s_grid_demo = [
    0xFFFFFFFFFFFFFFFF,  # 展开成 8 个 -1
    0xFFFFFFFFFFFFFF01,  # 展开成 [1, -1, -1, -1, -1, -1, -1, -1]
    0xFFFFFFFFFFFF0000,
    0xFFFFFFFFFFFF01FF,
]

def grid_entry(idx: int, table=iq1s_grid_demo) -> list[int]:
    """把一项 uint64 展开成 8 个 int8（低字节在前）"""
    if idx >= len(table):
        raise ValueError('IQ1_S demo only includes indices 0 to 3')
    return list(struct.unpack('<8b', struct.pack('<Q', table[idx])))

def decode_iq1_s(block: bytes, n: int) -> list[float]:
    assert len(block) == (n // 256) * 50
    out = []
    for i in range(0, len(block), 50):
        d   = f16_to_f32(block[i:i+2])
        qs  = block[i+2:i+34]
        qh  = struct.unpack('<8H', block[i+34:i+50])   # 8 个 uint16
        for ib in range(8):                              # 8 组 × 32 值
            dl = d * (2 * ((qh[ib] >> 12) & 7) + 1)
            delta = -IQ1S_DELTA if (qh[ib] & 0x8000) else IQ1S_DELTA
            for l in range(4):                           # 4 个 8 值子组
                idx = qs[ib*4 + l] | (((qh[ib] >> (3*l)) & 7) << 8)
                g = grid_entry(idx)
                for j in range(8):
                    out.append(dl * (g[j] + delta))
    assert len(out) == n
    return out

# 手工字节验证：d=1.0；qh[0] 高 3 位 = 0（尺度 = 1）、bit15 = 0（delta=+0.125）
# qs[0] = 0、qh[0] bit0-2 = 0 → 索引 0 → grid[0] = [-1]*8
# → y = 1*(2*0+1) * (-1 + 0.125) = -0.875
blk = b'\x00\x3c' + bytes(32) + b'\x00\x00' + bytes(14)
res = decode_iq1_s(blk, 256)
assert abs(res[0] - (-0.875)) < 1e-9
# 索引 1 → grid[1] = [1, -1, ...] → y[0] = 1 * (1 + 0.125) = 1.125
# 注意：要得到索引 1，改 qs[0]（索引低 8 bit），而不是 qh（qh 会污染高位/scale）
blk2 = bytearray(b'\x00\x3c' + bytes(32) + b'\x00\x00' + bytes(14))
blk2[2] = 0x01                                   # qs[0] = 1 → 索引低 8 位 = 1
res2 = decode_iq1_s(bytes(blk2), 256)
assert abs(res2[0] - 1.125) < 1e-9
print('C.7 IQ1_S：断言全部通过')
# endregion iq1-s

# region stq1
# 按附录 B.15 的字段顺序构造示意码表。具体模型需使用对应分支的真实表。
def decode_stq1_0(block: bytes, n: int) -> list[float]:
    assert n % 256 == 0 and len(block) == (n // 256) * 42
    out = [0.0] * n
    for i in range(0, len(block), 42):
        qs, sign = block[i:i+32], block[i+32:i+40]
        d = f16_to_f32(block[i+40:i+42])
        for g in range(64):
            pattern = (qs[g//2] >> (4 * (g % 2))) & 15
            zero, mag = divmod(pattern, 4)
            scale = -d if (sign[g//8] >> (g % 8)) & 1 else d
            start = i//42 * 256 + g//16 * 64 + g % 16
            for lane in range(4):
                if lane != zero:
                    rank = lane - int(lane > zero)
                    out[start + lane*16] = scale if (mag >> rank) & 1 else -scale
    return out

res = decode_stq1_0(bytes(range(32)) + bytes(8) + f32_to_f16(1.), 256)
assert all(res[start+j:start+j+64:16].count(0.) == 1
           for start in range(0, 256, 64) for j in range(16))
print('C.8 STQ1_0：示意分组断言通过')
# endregion stq1

# region ptq1
def decode_ptq1_0(block: bytes, n: int) -> list[float]:
    # 细纲口径：每块 128 值 = 28 字节
    assert len(block) == (n // 128) * 28
    out = []
    for i in range(0, len(block), 28):
        d    = f16_to_f32(block[i+26:i+28])
        main = block[i:i+24]         # 24 字节 × 5 trits = 120 个 trit
        rem  = block[i+24:i+26]        # 2 字节 × 4 trits = 8 个 trit
        trits = []
        for b in main:                 # 每字节拆 5 个 base-3 数字
            v = b
            for _ in range(5):
                trits.append(v % 3); v //= 3
        for b in rem:                  # 每字节拆 4 个
            v = b
            for _ in range(4):
                trits.append(v % 3); v //= 3
        assert len(trits) == 128
        # trit ∈ {0,1,2} → 值 {0,-1,+1}（约定：0=0, 1=+1, 2=-1 或 0=0,1=-1,2=+1，按 fork 文档）
        for t in trits:
            out.append(d * {0: 0.0, 1: -1.0, 2: 1.0}[t])
    assert len(out) == n
    return out

# 手工字节验证：d=1.0，main 全 0 → 全部 trit=0 → y 全 0
blk = bytes(26) + f32_to_f16(1.)
res = decode_ptq1_0(blk, 128)
assert all(v == 0.0 for v in res)
# 第一字节 = 1 → 第 1 个 trit = 1 → y[0] = -1
blk2 = b'\x01' + bytes(25) + f32_to_f16(1.)
res2 = decode_ptq1_0(blk2, 128)
assert res2[0] == -1.0
print('C.9 PTQ1_0：断言全部通过')
# endregion ptq1

# region compare
def cross_check(path: str, max_tensors: int = 5):
    import numpy as np
    from gguf import GGUFReader, dequantize

    decoders = {'Q4_0': decode_q4_0, 'Q4_K': decode_q4_k, 'Q6_K': decode_q6_k}
    checked = 0
    for t in GGUFReader(path).tensors:
        name = t.tensor_type.name
        if name not in decoders:
            continue
        ref = dequantize(t.data, t.tensor_type).reshape(-1)
        actual = decoders[name](t.data.tobytes(), int(t.n_elements))
        np.testing.assert_allclose(actual, ref, rtol=1e-6, atol=1e-6)
        print(t.name, name, 'OK')
        checked += 1
        if checked >= max_tensors:
            break
    if not checked:
        raise ValueError('没有可比对的 Q4_0、Q4_K 或 Q6_K 张量')
    print(f'交叉验证完成：{checked} 个张量全部一致')


if __name__ == '__main__':
    import sys
    if len(sys.argv) == 2:
        cross_check(sys.argv[1])
# endregion compare
