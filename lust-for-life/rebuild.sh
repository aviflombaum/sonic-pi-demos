#!/bin/bash
set -eu
cd "$(dirname "$0")"
mkdir -p work tracks renders
python="$HOME/Music/LustForLife/.venv/bin/python"
for script in warp drift arrange verify; do
 "$python" "$script.py"
done
bash export.sh
