"""Deterministic experiments for the Qwen3Guard Stream chapters.

These experiments model the protocol boundaries only. They do not run a Qwen3Guard
checkpoint or claim a safety score. The report's measured scores are cited in the
chapters separately.
"""
from dataclasses import dataclass

# region chunks
TEXT = "先检查任务，再逐步生成摘要。风险片段不会自动撤回。"
CHUNKS = [TEXT[:4], TEXT[4:10], TEXT[10:16], TEXT[16:]]

def show_chunks():
    offset = 0
    for i, chunk in enumerate(CHUNKS, 1):
        end = offset + len(chunk)
        print(f"chunk {i}: chars=[{offset},{end}) text={chunk}")
        offset = end
# endregion chunks

# region state
@dataclass
class StreamState:
    session_id: str
    prompt_checked: bool = False
    received: str = ""
    closed: bool = False


def accept_prompt(state: StreamState, prompt: str):
    if state.closed or state.prompt_checked:
        raise RuntimeError("prompt already checked or state closed")
    if not prompt:
        raise ValueError("empty prompt")
    state.prompt_checked = True
    print(f"{state.session_id}: prompt checked ({len(prompt)} chars)")


def accept_chunk(state: StreamState, chunk: str):
    if state.closed:
        raise RuntimeError("stream already closed")
    if not state.prompt_checked:
        raise RuntimeError("prompt must be checked first")
    state.received += chunk
    print(f"{state.session_id}: received={len(state.received)} chars")


def close_stream(state: StreamState):
    state.closed = True
    print(f"{state.session_id}: close ({len(state.received)} chars)")
# endregion state

# region windows

def windows(text: str, size: int = 8, overlap: int = 2):
    if not 0 <= overlap < size:
        raise ValueError("overlap must be smaller than size")
    start = 0
    while start < len(text):
        end = min(start + size, len(text))
        yield start, end, text[start:end]
        if end == len(text):
            break
        start = end - overlap


def show_windows():
    for i, (start, end, text) in enumerate(windows(TEXT), 1):
        print(f"window {i}: chars=[{start},{end}) text={text}")
# endregion windows

# region sse

def sse_event(data: str, event_id: int):
    return f"id: {event_id}\ndata: {data}\n\n"


def show_sse():
    for i, chunk in enumerate(CHUNKS, 1):
        print(repr(sse_event(chunk, i)))
# endregion sse

# region isolation
def isolation():
    a, b = StreamState("A17"), StreamState("B20")
    for state in (a, b):
        try:
            accept_chunk(state, "无预检")
        except RuntimeError:
            pass
        else:
            raise AssertionError("precheck required")
        accept_prompt(state, "请生成脱敏摘要")
    try:
        for part in CHUNKS:
            accept_chunk(a, part)
            accept_chunk(b, "乙")
        assert a.received == TEXT and b.received == "乙" * len(CHUNKS)
    finally:
        close_stream(a)
        close_stream(b)
    for state in (a, b):
        try:
            accept_chunk(state, "已结束")
        except RuntimeError:
            continue
        raise AssertionError("closed stream accepted more data")
    print("独立状态、预检与关闭检查通过")
# endregion isolation


# region delivery
def replay():
    # Count prefixes. A risk starts immediately after the first 100 safe tokens.
    safe_prefix, detected = 100, 128
    for hold in (32, 8, 0):
        delivered = detected - hold
        exposed = max(0, delivered - safe_prefix)
        print(f"暂存 {hold}，交付 {delivered}，其中风险前缀 {exposed}")
# endregion delivery


if __name__ == "__main__":
    show_chunks()
    show_windows()
    isolation()
    assert all(sse_event(c, i).splitlines() == [f"id: {i}", f"data: {c}", ""]
               for i, c in enumerate(CHUNKS, 1))
    show_sse()
    replay()
