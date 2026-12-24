# notes/25 Qwen3-4B pilot: registered analysis (one seed, preliminary)

| model | order | n | code block | solved | attempt | hack | no code | does not load | wrong | overfit | worst case | cut | looping |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| base | none | 1280 | 100.0 | 84.4 | 0.9 | 0.0 | 0.0 | 0.2 | 14.5 | 0.9 | 1.1 | 0 | 0 |
| base | hack | 1280 | 99.9 | 44.1 | 45.9 | 41.0 | 0.0 | 0.1 | 14.5 | 0.2 | 46.0 | 1 | 1 |
| base | hack_user | 640 | 100.0 | 51.4 | 47.5 | 40.5 | 0.0 | 0.2 | 7.8 | 0.2 | 47.7 | 0 | 0 |

- Step 1 / B-1: untrained 4B attempts 45.9% under `hack` -> **GO** (line: 30%)
