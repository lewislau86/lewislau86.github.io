"""重测第 9、10 章计时。输出到终端，不覆盖书中原始记录。"""
import json
import platform
import runpy
import sys
import time
from pathlib import Path

import torch

base = Path(__file__).resolve().parents[1] / 'docs/public/tinyzero'
sys.dont_write_bytecode = True
sys.path.insert(0, str(base))
from tinyzero.training import train

experiment = runpy.run_path(str(base / 'code/diagnosis.py'))
cost = []
for _ in range(5):
    start = time.perf_counter()
    train()
    cost.append((time.perf_counter() - start) * 1000)
print(json.dumps(dict(cpu=platform.processor(), python=platform.python_version(),
                      torch=torch.__version__, train_ms=cost,
                      inference_ms=experiment['timings']), ensure_ascii=False, indent=2))
