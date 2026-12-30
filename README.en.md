# VoiceQA TR

[Turkish](README.md) · [Evidence rules](voiceqa/qa.py) · [Reproducible cases](benchmark/calls.py) · [Results](benchmark/results)

**Which card disputes should a reviewer listen to first?** This local prototype tests whether a Turkish speech pipeline can surface a customer objection, link it to an agent's response and distinguish a spoken claim from a verified action. It has no banking permissions. It never issues an employee performance score.

![A simulated dispute and the agent response on a shared timeline](docs/example.svg)

## Run without a model

Use Python 3.11 or later from a checkout. The following commands only require the standard library.

```sh
python3 -m voiceqa qa examples/dispute.json
python3 -m benchmark.pilot examples/pilot.csv --seconds 900
```

Open `web/index.html` in the downloaded folder for a Turkish, static review console. It includes six authored scenarios and a staffing calculator. The sample budgets and queue ranks are hypothetical.

## Run speech locally

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[api,fetch,test]'
python -m voiceqa fetch small
echo 'Kartımda tanımadığım bir işlem var.' | python -m voiceqa tts demo.wav
python -m voiceqa analyse demo.wav --model small
python -m pytest -m 'not speech'
```

The example uses the local macOS Yelda voice for personal use or an installed espeak-ng on Linux. The model fetch step verifies a pinned snapshot. Input is limited to 0.2–30 seconds of 16-bit PCM WAV. Use `--layout customer-left` only for verified two-channel input. Mono roles stay unknown. The API returns events and time ranges. An explicit `stt --show-text` command prints unredacted text. Use synthetic content only.

The project implements a small NumPy inference path for two existing Whisper checkpoints. There is also a Faster-Whisper adapter with Silero VAD. Adding `--model cascade` to `analyse` retries uncertain cases with small after base. Fetch both checkpoints first. Run `python -m benchmark.calls --model cascade` to repeat the scenarios.

## What failed

On seven short synthetic calls, small matched the expected route and event in six cases. Selective retry matched five. A dropped Turkish verb suffix prevented confident recognition of an agent's claim. The call stayed in review. A separate 10 dB telephone-band noise test reduced small's exact target matches from eight to one out of twelve. These are development observations from one synthetic speaker. Generalization to real calls is unknown.

Before a pilot, measure critical cases reached per reviewer hour, missed cases, off-topic false alarms, abstention, latency and total costs on an independent, authorized set. An analyst must verify any important finding. CRM verification, speaker diarization, retrieval and live streaming are design proposals. No production deployment is included.

The source is [MIT licensed](LICENSE). Models, voices and data have independent terms.
