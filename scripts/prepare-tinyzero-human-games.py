"""复核第 27 章的 CC0 快照。默认离线，--download 重取归档，--engine PATH 重新标注。"""

import argparse
from collections import Counter
import gzip
import hashlib
from io import BytesIO
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
from threading import Timer
from urllib.request import Request, urlopen
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "docs/public/tinyzero"
ARCHIVE = PUBLIC / "data/human-games.zip"
MANIFEST = ROOT / "scripts/data/tinyzero-human-manifest.json"
sys.dont_write_bytecode = True
sys.path.insert(0, str(PUBLIC))
from tinyzero import Board, format_move, parse_move


# 仅识别 Gomoku Party v2 归档里的单行主线。
def replay(line, counts):
    root, *nodes = line.removesuffix(")").split(";")[1:]
    meta = dict(re.findall(r"([A-Z]+)\[([^\]]*)\]", root))
    if meta["XR"] != "FREESTYLE":
        return
    counts["自由规则"] += 1
    if meta["XER"] != "FIVE_IN_ROW":
        counts[meta["XER"]] += 1
        return
    counts["五连结束"] += 1
    assert meta["SZ"] == "15" and int(meta["XMC"]) == len(nodes)
    assert meta["CP"] == "CC0-1.0"
    stones = {}
    won = False
    for i, node in enumerate(nodes):
        if won:
            counts["终局后续下"] += 1
            return
        color, a, b = re.fullmatch(r"([BW])\[([a-o])([a-o])\]", node).groups()
        x, y = ord(a) - 97, ord(b) - 97
        assert color == "BW"[i % 2] and (x, y) not in stones
        stones[x, y] = color
        for dx, dy in ((1, 0), (0, 1), (1, 1), (1, -1)):
            length = 1
            for sign in (-1, 1):
                j = 1
                while stones.get((x + j*sign*dx, y + j*sign*dy)) == color:
                    length += 1
                    j += 1
            won |= length >= 5
    assert won and meta["RE"] == color + "+"
    counts["完整"] += 1
    if any(not (3 <= x <= 11 and 3 <= y <= 11) for x, y in stones):
        return
    board = Board()
    for x, y in stones:
        board.play((y - 3) * 9 + x - 3)
    assert board.result == (1 if color == "B" else -1)
    return dict(id=meta["GN"], result=board.result, record=board.record())


def symmetry_key(record):
    moves = [divmod(m, 9) for m in Board.from_record(record).moves]
    variants = []
    for _ in range(4):
        variants.extend((tuple(moves), tuple((r, 8-c) for r, c in moves)))
        moves = [(c, 8-r) for r, c in moves]
    return min(variants)


def suggest(engine, prefix):
    command = "BEGIN"
    if prefix:
        lines = [f"{m%9},{m//9},{1 if i%2 == len(prefix)%2 else 2}" for i, m in enumerate(prefix)]
        command = "BOARD\n" + "\n".join(lines) + "\nDONE"
    print("RESTART", command, sep="\n", file=engine.stdin, flush=True)
    for line in engine.stdout:
        if re.fullmatch(r"\d+,\d+", line.strip()):
            x, y = map(int, line.split(","))
            assert 0 <= x < 9 and 0 <= y < 9
            return 9*y + x
        if not line.startswith(("OK", "MESSAGE", "DEBUG")):
            raise RuntimeError(line)
    raise RuntimeError("Rapfi 提前退出")


def label(games, executable):
    with TemporaryDirectory() as work, subprocess.Popen(
        [Path(executable).resolve()], cwd=work, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True
    ) as engine:
        timeout = Timer(180, engine.kill)
        timeout.start()
        try:
            print("START 9\nINFO RULE 0\nINFO THREAD_NUM 1\nINFO MAX_DEPTH 3\nINFO SHOW_DETAIL 0",
                  file=engine.stdin, flush=True)
            assert suggest(engine, Board.from_record("A7 A8 B7 B9 C7 E4 D7 B2").moves) == parse_move("E7")
            cache = {}
            for game in games:
                if game["month"] == "2026-11":
                    continue
                moves = Board.from_record(game["record"]).moves
                labels = []
                for i in range(len(moves)):
                    prefix = moves[:i]
                    if prefix not in cache:
                        cache[prefix] = suggest(engine, prefix)
                    labels.append(format_move(cache[prefix]))
                game["teacher"] = " ".join(labels)
            print("END", file=engine.stdin, flush=True)
            engine.wait(timeout=5)
        finally:
            timeout.cancel()
            if engine.poll() is None:
                engine.kill()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true")
    parser.add_argument("--download", action="store_true")
    parser.add_argument("--engine", help="按 250615 的经典配置从干净目录启动 Rapfi")
    parser.add_argument("--source", type=Path, help="本地 YYYY-MM.sgf.gz 文件目录")
    args = parser.parse_args()
    files = {"manifest.json": MANIFEST.read_bytes()}
    manifest = json.loads(files["manifest.json"])
    assert manifest["license"] == "CC0-1.0"
    games, seen, counts = [], set(), Counter()
    for item in sorted(manifest["months"], key=lambda i: i["month"]):
        month = item["month"]
        name = f"source/{month}.sgf.gz"
        if args.download:
            request = Request("https://gomokuparty.com" + item["downloadUrl"],
                              headers={"User-Agent": "TinyZero/1.0 (+https://lewislau86.github.io/tinyzero/)"})
            with urlopen(request, timeout=45) as response:
                data = response.read()
        elif args.source:
            data = (args.source / Path(name).name).read_bytes()
        else:
            with ZipFile(ARCHIVE) as z:
                data = z.read(name)
        assert item["humanOnly"] and hashlib.sha256(data).hexdigest() == item["sha256"]
        files[name] = data
        lines = gzip.decompress(data).decode().splitlines()
        assert len(lines) == item["games"]
        counts["原始"] += len(lines)
        for line in lines:
            game = replay(line, counts)
            if game:
                key = symmetry_key(game["record"])
                if key not in seen:
                    if not games:
                        first_sgf = line
                    seen.add(key)
                    games.append(dict(month=month, **game))
    print(dict(counts), "去重后", len(games), flush=True)
    if args.engine:
        label(games, args.engine)
    else:
        with ZipFile(ARCHIVE) as z:
            old = [json.loads(row) for row in z.read("games.jsonl").splitlines()]
        assert len(old) == len(games)
        for game, cached in zip(games, old):
            if game["month"] < "2026-11":
                game["teacher"] = cached["teacher"]
            assert game == cached
    rows = ['"""第 27 章离线数据，由 scripts/prepare-tinyzero-human-games.py 生成。', '',
            'Gomoku Party (CC0-1.0) https://gomokuparty.com/database/',
            '归档月份、真人整盘、Rapfi 250615 逐手建议（11 月留出，未标注）。', '"""', '', f'FIRST_SGF = {first_sgf!r}', '', 'GAMES = (']
    for i, game in enumerate(games, 1):
        record, teacher = game["record"], game.get("teacher", "")
        moves = Board.from_record(record).moves
        if game["month"] != "2026-11":
            assert len(teacher.split()) == len(moves)
            assert all(parse_move(t) not in moves[:j] for j, t in enumerate(teacher.split()))
        else:
            assert not teacher
        files[f"records/{i:03d}.txt"] = (record + "\n").encode()
        rows.extend([f'    ("{game["month"]}", "{record}",', f'     "{teacher}"),'])
    files["games.jsonl"] = "".join(json.dumps(g) + "\n" for g in games).encode()
    files["README.txt"] = """TinyZero 第 27 章
Gomoku Party https://gomokuparty.com/database/ · CC0-1.0 https://creativecommons.org/publicdomain/zero/1.0/
manifest.json 源自 https://gomokuparty.com/api/v1/database，source 为对应月份原始 SGF 压缩包。
games.jsonl 只选完整的自由规则五连胜局，全盘限定在中央 d 至 l，映射到 A 至 I、1 至 9。
这会改变边界和候选动作。未按棋力筛选，不能代表原生 9×9 或职业对局。
month 为 UTC 终局月份，id 为原始 GN，result 黑胜 1、白胜 -1，record 为全盘落子。
records/*.txt 与 JSONL 行号对应，可用 python . --load records/001.txt --replay 逐手回放。
teacher 为 Rapfi 250615 内置经典配置在每个真实落子前的建议，单线程，RULE 0，MAX_DEPTH 3。
建议不能串成一盘棋。11 月只用于测试。引擎 https://github.com/dotb1ue/rapfi/releases/tag/250615
""".encode()
    buf = BytesIO()
    with ZipFile(buf, "w") as z:
        for name, data in files.items():
            z.writestr(ZipInfo(name), data, compress_type=ZIP_DEFLATED)
    for path, data in [(ARCHIVE, buf.getvalue()), (PUBLIC / "tinyzero/human_data.py", ("\n".join(rows) + "\n)\n").encode())]:
        if args.check:
            assert path.read_bytes() == data, path
        else:
            path.parent.mkdir(exist_ok=True, parents=True)
            path.write_bytes(data)


if __name__ == "__main__":
    main()
