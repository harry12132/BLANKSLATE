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

## Current limitations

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
