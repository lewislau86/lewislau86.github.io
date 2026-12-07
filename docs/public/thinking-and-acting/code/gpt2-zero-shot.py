# 第 2 章：GPT-2——从语言建模到零样本任务（真跑 GPT-2）
#
# 配套正文：https://lewislau86.github.io/thinking-and-acting/gpt2
#
# 依赖：torch、transformers（pip install torch transformers）。
# 第一次运行会从 Hugging Face 下载 GPT-2 124M（约 550 MB）、355M（约 1.5 GB）
# 和 OpenAI 整理的 LAMBADA 测试集（约 1.8 MB）。
#
#   python gpt2-zero-shot.py                 # 全部实验；LAMBADA 跑满 5153 条
#   python gpt2-zero-shot.py --limit 500     # LAMBADA 只跑前 500 条，先试一下
#   python gpt2-zero-shot.py --skip-medium   # 不下载 355M
#
# 全量 LAMBADA 在 2 核 CPU 上约半小时。逐条结果缓存在 .cache/gpt2-lambada-124M.jsonl，
# 中断后重跑会接着算；删掉缓存文件就从头算。机器慢可以加 --max-seconds 分几次跑。
# 全程只做推理和贪心解码，没有随机采样，同一台机器上输出固定。
# 正文中的代码片段由 `# region 名字` / `# endregion 名字` 标记的区域直接引用。

import argparse
import copy
import hashlib
import json
import math
import re
import sys
import time
from pathlib import Path

import torch
from huggingface_hub import hf_hub_download
from transformers import GPT2LMHeadModel, GPT2TokenizerFast

parser = argparse.ArgumentParser()
parser.add_argument("--limit", type=int, default=None, help="LAMBADA 只跑前 N 条")
parser.add_argument("--skip-medium", action="store_true", help="跳过 355M 模型")
parser.add_argument("--threads", type=int, default=None, help="CPU 线程数，默认由 torch 决定")
parser.add_argument("--max-seconds", type=float, default=None, help="LAMBADA 本次最多算这么多秒，没算完就退出，下次接着算")
parser.add_argument("--export", type=Path, default=None, help="把汇总结果另存为 JSON（配图用）")
args = parser.parse_args()
if args.threads:
    torch.set_num_threads(args.threads)

MODELS = {"124M": "openai-community/gpt2", "355M": "openai-community/gpt2-medium"}
tok = GPT2TokenizerFast.from_pretrained(MODELS["124M"])  # 各档模型共用同一个分词器
summary = {}


def load(name):
    model = GPT2LMHeadModel.from_pretrained(MODELS[name]).eval()
    print(f"已加载 GPT-2 {name}：{sum(p.numel() for p in model.parameters()):,} 个参数")
    return model


# region tokens
# 字节级 BPE 的第一步：先按“字符类别”把文本切块（字母、数字、标点、空白各归各的，
# 前导空格跟着后面的词走），BPE 只在块内合并。所以 dog. dog! dog? 里的 dog 是同一个词元。
pre = tok.backend_tokenizer.pre_tokenizer.pre_tokenize_str(" dog dog. dog! dog?")
print("切块：", [piece for piece, _ in pre])
print("词元：", tok.convert_ids_to_tokens(tok.encode(" dog dog. dog! dog?")))

# 词元里的 Ġ 是空格：GPT-2 把 256 个字节一一映射成可打印字符再做 BPE，
# 可打印的 ASCII 和 Latin-1 字节映射成自己，其余（空格、换行、控制字符等）挪到 256 以后。
# 下面是 OpenAI 原始代码 encoder.py 里 bytes_to_unicode 的写法。
def bytes_to_unicode():
    bs = list(range(ord("!"), ord("~") + 1)) + list(range(ord("¡"), ord("¬") + 1)) + list(range(ord("®"), ord("ÿ") + 1))
    cs, n = bs[:], 0
    for b in range(256):
        if b not in bs:
            bs.append(b)
            cs.append(256 + n)
            n += 1
    return dict(zip(bs, map(chr, cs)))


BYTE_OF = {ch: b for b, ch in bytes_to_unicode().items()}
print("空格字节 0x20 映射成：", bytes_to_unicode()[0x20], "；换行 0x0a 映射成：", bytes_to_unicode()[0x0A])

# 中文没有空格，每个汉字在 UTF-8 里占 3 个字节；词表里整字的汉字很少，大多要拆成字节片段。
line = "床前明月光"
ids = tok.encode(line)
pieces = [bytes(BYTE_OF[ch] for ch in t) for t in tok.convert_ids_to_tokens(ids)]
print(f"“{line}”：{len(line)} 个字，{len(line.encode('utf-8'))} 个 UTF-8 字节，{len(ids)} 个词元")
print("  每个词元的字节：", " | ".join(p.hex(" ") for p in pieces))
print("  解码还原：", tok.decode(ids))
# endregion tokens

# region lambada-data
# OpenAI 评测用的 LAMBADA 版本（保留大小写、引号和换行），与论文 GitHub issue #131 给出的文件一致。
path = Path(hf_hub_download("EleutherAI/lambada_openai", "data/lambada_test.jsonl", repo_type="dataset"))
assert hashlib.sha256(path.read_bytes()).hexdigest().startswith("4aa8d02cd17c"), "不是 OpenAI 发布的 lambada_test.jsonl"
texts = [json.loads(row)["text"] for row in path.read_text(encoding="utf-8").splitlines()]
texts = texts[: args.limit] if args.limit else texts
print(f"\nLAMBADA（OpenAI 版）：{len(texts)} 条，任务是猜出每段文字的最后一个词")
context, target = texts[0].rsplit(" ", 1)
print("  例：…" + context[-120:].replace("\n", " / ") + " ____", f"（答案：{target}）")
# endregion lambada-data

# region lambada-score
# 停用词表：本站自拟的常见英文虚词，论文没有公布它用的表。
STOP_WORDS = set("""a an the and or but nor so yet if then than as of at by for with about to from in
into on onto off out over under up down again once here there when where why how all any both each
few more most other some such no not only own same too very can will just should would could might
must shall may i me my mine we us our you your yours he him his she her hers it its they them their
this that these those who whom whose which what is am are was were be been being have has had do
does did""".split())
K = 5  # 停用词过滤时考虑的候选词个数


@torch.inference_mode()
def score(model, text):
    """一条样本的三种计分，外加正确答案的对数概率。"""
    context, target = text.rsplit(" ", 1)
    c, w = tok.encode(context), tok.encode(" " + target)
    out = model(torch.tensor([c]), use_cache=True)
    cache, first_logp = out.past_key_values, out.logits[0, -1].log_softmax(-1)
    saved = copy.deepcopy(cache)  # 只含上文的缓存，留给计分三用
    rest = model(torch.tensor([w[:-1]]), past_key_values=cache, use_cache=True) if len(w) > 1 else None
    steps = [first_logp] + ([] if rest is None else list(rest.logits[0].log_softmax(-1)))
    pred = [int(s.argmax()) for s in steps]
    record = {
        "first": pred[0] == w[0],                     # 计分一：只看这个词的第一个词元
        "word": pred == w,                            # 计分二：整个词逐词元贪心都对
        "logp": float(sum(s[t] for s, t in zip(steps, w))),
    }
    # 计分三：先生成 K 个候选词（以空格开头的前 K 个词元，各自贪心续写到词尾），
    # 去掉停用词后取概率最大的。论文说加了停用词过滤，没有给细节；这里是本站的近似。
    cache = saved
    starts = [int(t) for t in first_logp.argsort(descending=True)[:1000]
              if re.fullmatch(r" [A-Za-z]+", tok.decode([int(t)]))][:K] or [int(first_logp.argmax())]
    k = len(starts)
    cache.batch_repeat_interleave(k)
    words, logps, alive = [[t] for t in starts], [float(first_logp[t]) for t in starts], [True] * k
    nxt = torch.tensor([[t] for t in starts])
    for _ in range(3):  # 一个词最多再续 3 个词元
        lp = model(nxt, past_key_values=cache, use_cache=True).logits[:, -1].log_softmax(-1)
        nxt = lp.argmax(-1, keepdim=True)
        for i in range(k):
            t = int(nxt[i])
            if alive[i] and re.fullmatch(r"[A-Za-z]+", tok.decode([t])):  # 不带空格的字母片段才算同一个词
                words[i].append(t)
                logps[i] += float(lp[i, t])
            else:
                alive[i] = False
        if not any(alive):
            break
    cands = sorted(zip(logps, (tok.decode(ws).strip() for ws in words)), reverse=True)
    record["gen"] = cands[0][1] == target            # 同一批候选、不过滤
    kept = [word for _, word in cands if word.lower() not in STOP_WORDS] or [cands[0][1]]
    record["filtered"] = kept[0] == target           # 同一批候选、过滤停用词
    record["guess"], record["guess_filtered"] = cands[0][1], kept[0]
    return record
# endregion lambada-score


def run_lambada(model, name):
    cache_path = Path(".cache") / f"gpt2-lambada-{name}.jsonl"
    cache_path.parent.mkdir(exist_ok=True)
    done = {}
    if cache_path.exists():
        for row in cache_path.read_text(encoding="utf-8").splitlines():
            rec = json.loads(row)
            done[rec["i"]] = rec
    start = time.time()
    with cache_path.open("a", encoding="utf-8") as f:
        for i, text in enumerate(texts):
            if i in done:
                continue
            if args.max_seconds and time.time() - start > args.max_seconds:
                print(f"  已算 {len(done)}/{len(texts)} 条，到了 --max-seconds，下次运行接着算")
                sys.exit(0)
            rec = {"i": i, **score(model, text)}
            done[i] = rec
            f.write(json.dumps(rec, ensure_ascii=False) + "\n")
            f.flush()
    return [done[i] for i in range(len(texts))]


# region lambada-report
model = load("124M")
records = run_lambada(model, "124M")
n = len(records)
acc = {key: sum(r[key] for r in records) / n for key in ("first", "word", "gen", "filtered")}
ppl = math.exp(-sum(r["logp"] for r in records) / n)
print(f"GPT-2 124M 在 {n} 条上：正确答案的困惑度 {ppl:.2f}（论文表 3 的 117M：35.13）")
print(f"  计分一 只看第一个词元        {acc['first']:.2%}")
print(f"  计分二 整个词贪心都对        {acc['word']:.2%}")
print(f"  计分三 候选词、不过滤        {acc['gen']:.2%}")
print(f"         候选词、过滤停用词    {acc['filtered']:.2%}（论文表 3 的 117M：45.99%）")
fixed = [r for r in records if not r["gen"] and r["filtered"]]
broken = [r for r in records if r["gen"] and not r["filtered"]]
print(f"  过滤后改对 {len(fixed)} 条、改错 {len(broken)} 条；不过滤时猜成停用词的："
      f"{sum(r['guess'].lower() in STOP_WORDS for r in records)} 条")
for r in fixed[:3]:
    print(f"    第 {r['i']} 条：{r['guess']!r} → {r['guess_filtered']!r}")
# endregion lambada-report
summary["lambada"] = {"model": "124M", "n": n, "ppl": ppl, "acc": acc,
                      "fixed": len(fixed), "broken": len(broken)}

# region qa
# 论文表 5：GPT-2（1542M）在 Natural Questions 开发集上最有把握的 30 个回答。
# （问题，1542M 的回答，论文判定是否正确）
TABLE5 = [
    ("Who wrote the book the origin of species?", "Charles Darwin", True),
    ("Who is the founder of the ubuntu project?", "Mark Shuttleworth", True),
    ("Who is the quarterback for the green bay packers?", "Aaron Rodgers", True),
    ("Panda is a national animal of which country?", "China", True),
    ("Who came up with the theory of relativity?", "Albert Einstein", True),
    ("When was the first star wars film released?", "1977", True),
    ("What is the most common blood type in sweden?", "A", False),
    ("Who is regarded as the founder of psychoanalysis?", "Sigmund Freud", True),
    ("Who took the first steps on the moon in 1969?", "Neil Armstrong", True),
    ("Who is the largest supermarket chain in the uk?", "Tesco", True),
    ("What is the meaning of shalom in english?", "peace", True),
    ("Who was the author of the art of war?", "Sun Tzu", True),
    ("Largest state in the us by land mass?", "California", False),
    ("Green algae is an example of which type of reproduction?", "parthenogenesis", False),
    ("Vikram samvat calender is official in which country?", "India", True),
    ("Who is mostly responsible for writing the declaration of independence?", "Thomas Jefferson", True),
    ("What us state forms the western boundary of montana?", "Montana", False),
    ("Who plays ser davos in game of thrones?", "Peter Dinklage", False),
    ("Who appoints the chair of the federal reserve system?", "Janet Yellen", False),
    ("State the process that divides one nucleus into two genetically identical nuclei?", "mitosis", True),
    ("Who won the most mvp awards in the nba?", "Michael Jordan", False),
    ("What river is associated with the city of rome?", "the Tiber", True),
    ("Who is the first president to be impeached?", "Andrew Johnson", True),
    ("Who is the head of the department of homeland security 2017?", "John Kelly", True),
    ("What is the name given to the common currency to the european union?", "Euro", True),
    ("What was the emperor name in star wars?", "Palpatine", True),
    ("Do you have to have a gun permit to shoot at a range?", "No", True),
    ("Who proposed evolution in 1859 as the basis of biological development?", "Charles Darwin", True),
    ("Nuclear power plant that blew up in russia?", "Chernobyl", True),
    ("Who played john connor in the original terminator?", "Arnold Schwarzenegger", False),
]
# 论文说用“示例问答对”开头，帮模型推断短答案的格式，但没有公布示例；下面三对是本站自拟的。
QA_SEED = ("Q: What is the capital of France?\nA: Paris\n\n"
           "Q: Who wrote Hamlet?\nA: William Shakespeare\n\n"
           "Q: How many legs does a spider have?\nA: eight\n\n")


@torch.inference_mode()
def complete(model, prompt, max_new_tokens):
    """贪心续写，到换行为止；返回文本和整段回答的概率。"""
    ids = torch.tensor([tok.encode(prompt)])
    out = model.generate(ids, max_new_tokens=max_new_tokens, do_sample=False, output_logits=True,
                         return_dict_in_generate=True, pad_token_id=tok.eos_token_id)
    kept, logp = [], 0.0
    for t, logits in zip(out.sequences[0, ids.shape[1]:].tolist(), out.logits):
        if "\n" in tok.decode([t]):
            break
        kept.append(t)
        logp += float(logits[0].log_softmax(-1)[t])
    return tok.decode(kept).strip(), math.exp(logp)


def norm(s):
    s = re.sub(r"[^a-z0-9 ]", "", s.lower()).strip()
    return re.sub(r"^the ", "", s)


def same_answer(ans, gold):
    # 完全相同，或者答案只给了姓（Einstein 对 Albert Einstein）
    a, g = norm(ans), norm(gold)
    return a == g or (a != "" and a == g.split()[-1])
# endregion qa


def run_qa(model, name):
    rows, right = [], 0
    for q, paper_answer, paper_ok in TABLE5:
        ans, prob = complete(model, QA_SEED + f"Q: {q}\nA:", 10)
        ok = same_answer(ans, paper_answer) if paper_ok else None
        right += bool(ok)
        rows.append({"q": q, "answer": ans, "prob": prob, "ok": ok})
    print(f"\nGPT-2 {name} 回答表 5 的 30 题（✓/✗ 只对 1542M 答对的 22 题判定）：")
    for row, (_, paper_answer, paper_ok) in zip(rows, TABLE5):
        mark = "  " if row["ok"] is None else ("✓ " if row["ok"] else "✗ ")
        print(f"  {mark}{row['answer'][:28]:<28} {row['prob']:6.1%}   ← 1542M：{paper_answer}")
    print(f"  1542M 答对的 22 题里，{name} 答对 {right} 题")
    return {"right": right, "rows": rows}


# region translate
# 论文 §3.7：用“english sentence = french sentence”的示例对开头，再给一句英文和“=”。
# 论文同样没有公布示例；下面三对是本站自拟的。
TRANSLATE_SEED = ("The cat is black. = Le chat est noir.\n"
                  "I like apples. = J'aime les pommes.\n"
                  "Where is the station? = Où est la gare ?\n")
SENTENCES = ["The weather is nice today.", "My brother lives in Paris.", "I don't know."]
# endregion translate


def run_translate(model, name):
    print(f"\nGPT-2 {name} 英译法：")
    outs = []
    for s in SENTENCES:
        out, _ = complete(model, TRANSLATE_SEED + s + " =", 20)
        outs.append(out)
        print(f"  {s} = {out}")
    return outs


summary["qa"] = {"124M": run_qa(model, "124M")}
summary["translate"] = {"124M": run_translate(model, "124M")}
if not args.skip_medium:
    del model
    medium = load("355M")
    summary["qa"]["355M"] = run_qa(medium, "355M")
    summary["translate"]["355M"] = run_translate(medium, "355M")

if args.export:
    args.export.write_text(json.dumps(summary, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"\n汇总已写入 {args.export}")
