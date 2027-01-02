#!/usr/bin/env bash
# Installs into its own venv. Needs Python 3.12 or 3.13, FFmpeg, about 1.5 GB of disk. Models come from GitHub and Google storage, checked by SHA-256.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd); home="${CHARACTER_MOTION_HOME:-$HOME/.cache/character-motion}"; mkdir -p "$home/models"
for t in ffmpeg ffprobe curl; do command -v $t >/dev/null || { echo "Thiếu $t, hãy cài trước" >&2; exit 1; }; done
py="${PYTHON:-}"; if [[ -z $py ]]; then for p in python3.13 python3.12 python3; do if command -v $p >/dev/null && $p -c 'import sys; sys.exit(not (3,12) <= sys.version_info[:2] <= (3,13))'; then py=$p; break; fi; done; fi
[[ -n $py ]] || { echo "Cần Python 3.12 hoặc 3.13" >&2; exit 1; }
[[ -x "$home/venv/bin/python" ]] || "$py" -m venv "$home/venv"
"$home/venv/bin/pip" install -q --disable-pip-version-check -r "$here/requirements.txt"
"$home/venv/bin/python" -I - "$here/config/models.json" "$home/models" <<'PY'
import hashlib, json, pathlib, subprocess, sys
def sha(f):
    h = hashlib.sha256()
    with open(f, 'rb') as q:
        while b := q.read(1 << 20): h.update(b)
    return h.hexdigest()
for n, m in json.load(open(sys.argv[1], encoding='utf-8')).items():
    f = pathlib.Path(sys.argv[2])/m['file']
    if not f.exists() or sha(f) != m['sha256']:
        print('tải', n); t = f.with_suffix('.part'); subprocess.run(['curl', '-sSfL', '--retry', '3', '-o', str(t), m['url']], check=True)
        if sha(t) != m['sha256']: sys.exit(f'Sai mã kiểm tra: {n}')
        t.replace(f)
print('đủ model')
PY
if [[ "${1:-}" == --voice ]]; then
  "$home/venv/bin/pip" install -q --disable-pip-version-check -r "$here/requirements-voice.txt"; n=sherpa-onnx-supertonic-3-tts-int8-2026-05-11
  if [[ ! -f "$home/voice/vocoder.int8.onnx" ]]; then mkdir -p "$home/voice"; t=$(mktemp -d); curl -sSfL --retry 3 -o "$t/v.tar.bz2" "https://github.com/k2-fsa/sherpa-onnx/releases/download/tts-models/$n.tar.bz2"
    echo "82fa96f91c4ef8abaae3a14a3f4153facf88bed821d1f7331cec2700f432c427  $t/v.tar.bz2" | sha256sum -c --quiet; tar -xjf "$t/v.tar.bz2" -C "$t"; cp "$t/$n"/* "$home/voice/"; rm -rf -- "$t"; fi; echo "đủ giọng đọc"
fi
echo "Xong. Chạy: bash \"$here/character-motion\" ảnh.png \"câu mô tả\""
