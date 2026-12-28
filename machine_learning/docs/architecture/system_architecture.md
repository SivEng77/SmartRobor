# System boundary

Flutter sends authenticated project inputs to Laravel. Laravel checks ownership and writes project state to PostgreSQL/PostGIS. It calls FastAPI directly over a private network for stateless screening and stores the returned versioned snapshot. FastAPI has no user database credentials. Recompute on edit. Never cache one user's finances for another. Only public POI aggregations are cached per process.

Python owns calculations, geographic queries, risk flags and scoring. src/financial_engine.py is the formula authority for both APIs. No model is required online. An optional NarrativeProvider may paraphrase explanation text only after separate authorization. Never transmit records or use generated text as numeric input.