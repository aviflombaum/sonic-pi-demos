#!/bin/zsh
cd "${0:A:h}"
url=http://127.0.0.1:8128
if curl -fsS "$url/session.json" | grep -q 'tracks/Kick.flac'; then
  open "$url"
else
  (sleep 1; open "$url") &
  exec python3 serve.py
fi
