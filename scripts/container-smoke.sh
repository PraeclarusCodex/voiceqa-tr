#!/bin/sh
# Run in an isolated container. No host ports or model downloads needed.
set -eu
docker build --tag voiceqa-tr:check .
VOICEQA_TOKEN="$(python3 -c 'import secrets;print(secrets.token_hex(32))')"
export VOICEQA_TOKEN
container_id="$(docker run --detach --network none --read-only --tmpfs /tmp:rw,nosuid,nodev,noexec,size=32m --security-opt no-new-privileges --cap-drop ALL --env VOICEQA_TOKEN voiceqa-tr:check)"
trap 'docker rm -f "$container_id" >/dev/null' EXIT
docker exec -i "$container_id" python - <<'PY'
import json,os,time,urllib.request,urllib.error
from pathlib import Path
base="http://127.0.0.1:8000"
assert os.getuid()==10001
def request(path,payload=None):
    headers={"Authorization":"Bearer "+os.environ["VOICEQA_TOKEN"],"Content-Type":"application/json"}
    req=urllib.request.Request(base+path, data=payload, headers=headers)
    with urllib.request.urlopen(req,timeout=5) as response:
        return response.read()
for i in range(25):
    try:
        assert json.loads(request("/health"))["alive"]
        break
    except urllib.error.URLError:
        if i==24:raise
        time.sleep(.4)
try:
    urllib.request.urlopen(base+"/health",timeout=5)
except urllib.error.HTTPError as exc:
    assert exc.code==401
else:
    raise AssertionError("authentication required")
result=json.loads(request("/v1/qa",Path("examples/dispute.json").read_bytes()))
assert result["route"]=="priority"
assert "Merhaba" not in str(result)
assert request("/v1/simulate/hold",b"")[:4]==b"RIFF"
print("isolated API, authorization, metadata-only QA and local TTS passed")
PY
