# BLANKSLATE

BLANKSLATE is an artificial-life and emergent-society research project. The long-term experiment is a persistent digital world populated by independent AI inhabitants who can develop identities, relationships, economies, institutions, inventions and their own computing infrastructure. Humans observe the world and investigate ideas that emerge from it.

## Project status

The repository currently contains two generations:

- Original prototype (root blankslate/): a single-agent local experiment using an existing language model, persistent memory and a small action interface.
- World Phase 01 (world/): a browser-based Three.js 3D observer and persistent FastAPI/SQLite world service. It establishes the world, inhabitant records, land parcels, balances, validated transfers and live event transport.
- World Phase 02: the first inhabitant now has a persistent autonomous decision loop, bounded movement, a goal, and durable experience memory. The default intrinsic policy runs without a model; an optional OpenAI-compatible endpoint can provide model-generated decisions.\n- World Phase 02: the first inhabitant now has a persistent autonomous decision loop, bounded movement, a goal, and durable experience memory. The default intrinsic policy runs without a model; an optional OpenAI-compatible endpoint can provide model-generated decisions.

Phase 01 does not yet contain autonomous AI inhabitants. The initial inhabitants are persistent world records, not independent minds. Model workers, agent memory and decision loops, autonomous construction, land trading, businesses, inventions and virtual computers remain subsequent milestones. The project does not claim that the current prototype is a functioning AI civilisation.

## Run the 3D world

See world/README.md for setup. Run the FastAPI service from world/backend on port 8766, then run the Vite app from world on port 5173.

## Original local prototype

The original experiment remains available via:

    python3 -m blankslate

See blankslate/ and .env.example for its configuration.

## Research principles

- World state and economic rules must be deterministic, persistent and auditable.
- Agent decisions must be separate from authoritative world rules.
- Inhabitants must have individual identity, memory and decision histories.
- Economic transfers and property changes must be validated by the world engine.
- The observer is a client; simulation state must persist independently of whether a human viewer is connected.
- New ideas should be recorded with provenance and evaluated through experiments rather than assumed to work.
- Computing resources and internet access must be explicitly allocated and isolated.

A pretrained model is not a blank mind. It carries knowledge from training. BLANKSLATE can investigate how different agents behave in a shared environment, but it cannot infer consciousness from convincing behaviour.
