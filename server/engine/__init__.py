"""Offline surf engine prototype (research/ENGINE_UPGRADE_BRIEF.md).

Stdlib only. Nothing in this package is imported by the live Vercel
functions (server/api/*.py, server/coast.py) or by the client (docs/).
It is offline research tooling: run it from the server/ directory, e.g.

    cd server && python3 -m engine.landmarks
    cd server && python3 -m engine.run_prototype
    cd server && python3 -m unittest discover -s engine/tests -t .

Downloads are cached outside the repo (SOCAL_ENGINE_CACHE, default
~/.cache/socal-coast-engine). Any calibration output goes to
~/socal-coast-private-staging/, never into this repo.

MOP output is a model. Everything derived from it here is labeled
model-as-truth or model-derived, never observations.
"""
