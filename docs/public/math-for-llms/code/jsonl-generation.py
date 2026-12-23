# %% 准备一段会换行的手册
# 导读：改变正文里的换行数，猜一猜序列化后有几行。
from hashlib import sha256
import json

source = [("A1", "末班几点\n八点"), ("A2", ""), ("A3", "北岸上船"),
          ("A1", "重复编号"), ("B1", "儿童半票"), ("B2", "只收船票"), ("B3", "东岸停航")]
print("输入", len(source), "第一段正文行数", len(source[0][1].splitlines()))

# %% 一次处理一条输入
# 导读：隔离条目仅含行号和原因。这里以首次通过检查的编号为准。
# region stream
def records(rows, rejects):
    seen = set()
    for line, (key, text) in enumerate(rows, 1):
        if not isinstance(key, str) or not key.strip():
            rejects.append((line, "编号无效"))
        elif not isinstance(text, str) or not text.strip():
            rejects.append((line, "空正文"))
        elif key in seen:
            rejects.append((line, "重复编号"))
        else:
            seen.add(key)
            yield dict(id=key, text=text, line=line, source="ferry-v1")


def encode(r):
    body = json.dumps(r, sort_keys=True, ensure_ascii=False,
                      allow_nan=False, separators=(",", ":"))
    return (body + "\n").encode("utf-8")
# endregion stream


first = encode(next(records(source, [])))
assert json.loads(first)["text"] == source[0][1]
print("物理行数", first.count(b"\n"), "首行字节", len(first))

# %% 分片缓冲区只保留当前一片
# 导读：容量改为 3，再看尾片大小。最后一片没有填满也要写出。
# region shards
def chunks(stream, size):
    if size <= 0:
        raise ValueError("分片容量必须为正")
    buffer = []
    for record in stream:
        buffer.append(encode(record))
        if len(buffer) == size:
            yield b"".join(buffer)
            buffer.clear()
    if buffer:
        yield b"".join(buffer)


rejects = []
parts = list(chunks(records(source, rejects), 2))
sizes = [p.count(b"\n") for p in parts]
print("分片行数", sizes, "隔离", rejects)
# endregion shards

# %% 从字节流复读，并模拟最后一行被截断
# 导读：完整数据和人为损坏的副本分别解析。观察缺少结束大括号的后果。
def audit(blob):
    ok, bad = [], []
    lines = blob.removesuffix(b"\n").split(b"\n") if blob else []
    for n, line in enumerate(lines, 1):
        try:
            ok.append(json.loads(line.decode("utf-8"))["id"])
        except (ValueError, KeyError, TypeError):
            bad.append(n)
    return ok, bad


blob = b"".join(parts)
ids, broken = audit(blob)
assert len(set(ids)) == len(ids) == len(source) - len(rejects) and not broken
print("复读", ids, "损坏副本错误行", audit(blob[:-2])[1])

# %% 按片重放，验证摘要与顺序
# 导读：逐条观察输入、有效和隔离计数。分片摘要只用于校验本次输出。
again = chunks(records(source, []), 2)
assert [sha256(p).digest() for p in parts] == [sha256(p).digest() for p in again]
frames = []
for n, (key, _) in enumerate(source, 1):
    bad = sum(j <= n for j, _ in rejects)
    reason = dict(rejects).get(n, "写入")
    frames.append(dict(cells=[["输入行", str(n)], ["编号", key], ["通过", str(n-bad)],
                              ["隔离", str(bad)]], caption=f"第 {n} 行的处理结果为「{reason}」。"))
print(f"有效率 {len(ids)/len(source):.2%}  总字节 {len(blob)}  重放一致")
