# Houma — style-specific production adapter

Use these tested tools with authorized original cast/art/stem sources; they are not a universal animation engine. The completed Houma episode and current private production versions remain in the canonical Studio Drive production index. Historical episode-specific choreography, directors, boards and private receipts are archived, never copied into shared software.

- [Reusable adapter and entrypoints](dot/README.md)
- [Contact-first animation](docs/CONTACT-FIRST-MOTION.md) and [director contract](docs/DIRECTOR-CONTRACT.md)
- [Native scene and delivery contracts](scene_config.py), [delivery gate](packaging_gate.py), [CLI](cli.py)
- Set `HOUMA_ASSETS` to the authorized cast tree or parent containing `houma-excellence/` and `art/`. Run the offline package suite; asset-dependent tests explicitly skip if that fixture is unavailable. Re-run with actual assets before asserting renderer readiness.

```sh
python cli.py validate-scene examples/scene-config.example.json
python -m unittest discover -s tests
python cli.py proof --out-dir /tmp/studio-proof --seconds 1 --workers 1
```

Proof frames are deliberately marked as substitute staging, not an episode, and silent previews are never publishable. Optional Blender builders require separately verified local tools. Rights and owner release approval remain separate.
