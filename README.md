# Python Data Models Benchmark: dict vs dataclass vs TypedDict vs Pydantic vs msgspec vs attrs

Reproducible micro-benchmark accompanying the article:
[TypedDict vs dataclass vs Pydantic: Which to Use in Python](https://www.alekseialeinikov.com/en/blog/topics/programming/stop-passing-raw-dicts-around-python-models-2026)
(German version: [TypedDict, Dataclass oder Pydantic](https://www.alekseialeinikov.com/de/blog/topics/programming/python-dicts-unter-kontrolle-modelle-statt-rohdaten-2026)).

## What It Tests

How long it takes to turn one JSON payload (`215` bytes: a nested `profile` object with camelCase keys, two string lists) into a Python object, and how much memory each resulting object holds.

| Variant | What happens | Validates types |
| --- | --- | --- |
| `dict (json.loads)` | standard library only | no |
| `dataclass (manual map)` | `json.loads` + frozen, slotted `@dataclass` built by hand | no |
| `msgspec Struct` | `msgspec.json.Decoder(MUser)` | yes |
| `attrs + cattrs` | `json.loads` + `cattrs.Converter(use_alias=True).structure` | yes |
| `TypedDict + TypeAdapter` | Pydantic `TypeAdapter(TUser).validate_json` | yes |
| `Pydantic BaseModel` | `PUser.model_validate_json(raw)` | yes |
| `Pydantic from dict` | `PUser.model_validate(json.loads(raw))` | yes |

Method: `timeit`, 20,000 calls per run, 7 runs, the first run discarded as warm-up, median per call. Memory: `tracemalloc` over 50,000 objects, bytes per object. Before timing, a sanity check asserts every variant decodes the same `user_id` and first name.

## Quick Start

```bash
python3.15 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python -I bench.py
```

The script prints the interpreter and library versions, then one line per variant: µs per decode, ratio to `json.loads`, bytes per object.

Numbers in the article were measured on Python 3.15.2 (macOS, arm64). Expect absolute values to differ on your machine; the ordering is what matters. Repeated full runs agreed within about 15 %.

## Caveats

This decodes one small payload in a loop. It is not a web framework benchmark: real request handling is dominated by I/O. Use it to judge whether validation can become a bottleneck, not how fast an API will be.
