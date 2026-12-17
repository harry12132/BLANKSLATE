# BLANKSLATE

An artificial-life experiment: one local model, a bounded empty world, persistent memory, and a continuous decision loop. The experiment does not assign a civilisation objective or prescribe what the agent should create.

## Important experimental limitation

The first version uses an existing Ollama language model. It is **not** a blank or newly born intelligence: its weights contain knowledge learned during pretraining. BLANKSLATE withholds environmental facts and goals; it cannot erase the model's prior knowledge. A genuinely developmental system with no inherited human concepts is a separate research problem.

## What exists in v0.1

- A 10,000-hectare (10 km × 10 km) flat, empty coordinate plane.
- One agent viewpoint, initially at the centre.
- A continuous local decision loop with persistent SQLite memory and recent activity context.
- A small action vocabulary: observe, move, draw generic geometry, write Python, execute Python, remember, wait.
- Persistent geometric primitives (points, lines, polygons, circles) that the agent can arrange without any prebuilt concept of buildings or objects.
- A read-only world boundary and host-resource limits.
- A local observer UI showing world state, decisions, memory, and execution output.
- Optional Docker-backed code execution with networking disabled and resource limits.

No houses, resources, inhabitants, currency, terrain features, or civilisation mechanics are preloaded. The only world-construction primitives are generic 2D geometry; there is no built-in concept of a house, road, tree, resource, or settlement.

## Requirements

- Python 3.10+
- Ollama installed and running locally
- A model pulled in Ollama (default: `qwen3:4b`)
- Docker Desktop for code execution (recommended; execution is disabled if Docker is unavailable)

The agent can still observe and make decisions without Docker. It cannot execute generated code unless Docker is available.

## Run

```bash
git clone https://github.com/harry12132/BLANKSLATE.git
cd BLANKSLATE
cp .env.example .env
ollama pull qwen3:4b
ollama serve
```

In another terminal:

```bash
python3 -m blankslate
```

The agent starts automatically when the observer starts. Open http://127.0.0.1:8765.

If Ollama is already running, do not start a second `ollama serve` process.

For a Mac that should remain awake while the experiment runs, launch it with:

```bash
caffeinate -i python3 -m blankslate
```

The process must remain running for the experiment to continue. To install it as a macOS login service that automatically restarts after a crash:

```bash
python3 scripts/launch_agent.py
```

To remove the service:

```bash
python3 scripts/launch_agent.py --uninstall
```

The installer uses `launchd` and `caffeinate -i` when available. This prevents idle sleep while the service runs, but closing the MacBook lid or shutting down still stops computation. Keep the Mac connected to power for long experiments. Logs are written to `data/logs/`.

## Configuration

Edit `.env` or export environment variables:

- `BLANKSLATE_MODEL`: Ollama model name (default `qwen3:4b`)
- `OLLAMA_URL`: default `http://127.0.0.1:11434`
- `BLANKSLATE_TICK_SECONDS`: minimum pause between decisions (default `8`)
- `BLANKSLATE_HOST`: defaults to loopback only
- `BLANKSLATE_PORT`: defaults to `8765`

## Safety boundary

Generated code runs only inside a Docker container with no network, a read-only container filesystem, a read-only agent workspace, memory/CPU/PID limits, and a timeout. It does not receive host credentials or arbitrary host mounts. Do not weaken these settings to give the agent unrestricted access to your Mac.

The world definition and resource limits are controlled by the host and are not writable through agent actions. Agent-created files live in `data/agent_workspace`; experiment state lives in `data/blankslate.sqlite3`.

## Research notes

This is an experiment in open-ended behaviour, not evidence of consciousness, independent desires, or self-improving intelligence. A language model's outputs remain shaped by training, prompting, tool design, and resource limits. Log and inspect behaviour rather than interpreting it as proof of inner experience.

## Current scope

v0.1 deliberately has one agent and Python execution only. It does not implement self-replication, network access, real cryptocurrency, external accounts, or self-modification of model weights. It can write and execute programs in its isolated workspace, but cannot rewrite the host runtime or add executable actions to its own control loop. Those capabilities should be evaluated separately after the basic experiment is stable.
