#!/bin/sh
cd "$(dirname "$0")" || exit 1
python3 -B . --puzzle || { echo '启动失败，请检查是否装有 Python 3.10 或更新版本。按回车退出。'; read -r answer; }
