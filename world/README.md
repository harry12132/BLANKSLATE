# BLANKSLATE World — Phase 01

The browser-based 3D observer and persistent world API. This is the first foundation for the civilisation simulation, not yet the full autonomous society.

## Implemented

- Three.js 3D terrain covering a 10 km × 10 km world.
- Flyable/orbitable spectator camera, top-down view, zoom and pan.
- Persistent starter inhabitant records with separate identities, personality descriptions, positions and balances.
- 100 unowned land parcels represented in the world API.
- SQLite persistence for inhabitants, parcels, events and transactions.
- FastAPI endpoints for world state, event history, adding inhabitants, moving inhabitants and transferring credits.
- WebSocket event feed for live updates.
- Browser inspector for inhabitants and live event panel.

## Phase 02 — first autonomous inhabitant\n\nThe first inhabitant now runs a persistent background decision loop when the API starts. It selects exploration goals, moves through the world under server-side bounds, records each decision and outcome, and retains up to 200 experience memories in SQLite. The observer exposes its current goal, recent public rationale, decision count and recent memories. The default intrinsic policy works without a language model; it is an autonomous behaviour baseline, not evidence of consciousness or a pretrained model.\n\nAn optional OpenAI-compatible chat-completions endpoint can supply model decisions. Set `BLANKSLATE_LLM_BASE_URL` (for example, an Ollama `/v1/chat/completions` endpoint), `BLANKSLATE_LLM_MODEL`, and optionally `BLANKSLATE_LLM_API_KEY`. The world engine validates model coordinates and limits each movement to 65 metres before applying it. If the model endpoint is absent or unavailable, the inhabitant continues using the intrinsic policy. Set `BLANKSLATE_AGENT_INTERVAL` to change the decision interval (default 8 seconds).\n\n## Current limitations

The starter inhabitants are records, not autonomous AI minds. The UI does not pretend otherwise. Their individual model workers, memory, decision loops, social interactions, land-market rules, building system, inventions and virtual computers are not implemented in this phase. The transaction endpoint is a real, validated ledger transfer, but it is not yet initiated by autonomous agents. Terrain is a visual procedural surface, not a physically simulated environment.

The original root-level local prototype remains intact.

## Run locally

Terminal 1 — world API:

    cd world/backend
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -r requirements.txt
    uvicorn app:app --reload --host 127.0.0.1 --port 8766

Terminal 2 — 3D observer:

    cd world
    npm install
    npm run dev

Open the forwarded Vite port at http://localhost:5173. Vite proxies API and WebSocket requests to the local API process, so the API port does not need to be public. SQLite is created at world/backend/data/world.sqlite3. Set BLANKSLATE_DB to change its location.

## Controls

- Drag: orbit
- Right-drag: pan
- Scroll: zoom
- WASD: move camera
- Q / E: lower or raise camera
- Shift: faster movement
- F: free camera
- T: top-down
- H: world view

Set VITE_API_URL when the API is hosted elsewhere.
