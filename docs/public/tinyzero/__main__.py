"""从仓库根目录运行 python3 docs/public/tinyzero 即可开局。"""

import sys
from tinyzero.__main__ import main

if len(sys.argv) == 1:
    sys.argv.append("--puzzle")
main()
