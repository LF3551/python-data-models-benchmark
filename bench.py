"""Decode one JSON user payload into different model types; measure time and memory.

Run: python -I bench.py   (Python 3.15, pydantic 2.14.4, msgspec 0.23.0, attrs 26.1.0, cattrs 26.2.1)
"""
import gc
import importlib.metadata
import json
import platform
import statistics
import timeit
import tracemalloc
from dataclasses import dataclass
from typing import TypedDict

import attrs
import cattrs
import msgspec
import pydantic
from pydantic import BaseModel, Field, TypeAdapter

RAW = json.dumps({
    "user_id": 42,
    "email": "ada@example.com",
    "active": True,
    "score": 97.5,
    "profile": {"firstName": "Ada", "lastName": "Lovelace", "country": "GB"},
    "permissions": ["read", "write", "admin"],
    "tags": ["beta", "eu"],
}).encode()


# 1. plain dict -----------------------------------------------------------
def v_dict(raw):
    return json.loads(raw)


# 2. dataclass with manual mapping, no validation ---------------------------
@dataclass(slots=True, frozen=True)
class DProfile:
    first_name: str
    last_name: str
    country: str


@dataclass(slots=True, frozen=True)
class DUser:
    user_id: int
    email: str
    active: bool
    score: float
    profile: DProfile
    permissions: list[str]
    tags: list[str]


def v_dataclass(raw):
    d = json.loads(raw)
    p = d["profile"]
    return DUser(d["user_id"], d["email"], d["active"], d["score"],
                 DProfile(p["firstName"], p["lastName"], p["country"]),
                 d["permissions"], d["tags"])


# 3. Pydantic BaseModel -----------------------------------------------------
class PProfile(BaseModel):
    first_name: str = Field(alias="firstName")
    last_name: str = Field(alias="lastName")
    country: str


class PUser(BaseModel):
    user_id: int
    email: str
    active: bool
    score: float
    profile: PProfile
    permissions: list[str]
    tags: list[str]


def v_pydantic(raw):
    return PUser.model_validate_json(raw)


def v_pydantic_dict(raw):
    return PUser.model_validate(json.loads(raw))


# 4. TypedDict validated by Pydantic TypeAdapter ----------------------------
class TProfile(TypedDict):
    firstName: str
    lastName: str
    country: str


class TUser(TypedDict):
    user_id: int
    email: str
    active: bool
    score: float
    profile: TProfile
    permissions: list[str]
    tags: list[str]


T_ADAPTER = TypeAdapter(TUser)


def v_typeddict(raw):
    return T_ADAPTER.validate_json(raw)


# 5. msgspec Struct ---------------------------------------------------------
class MProfile(msgspec.Struct, rename="camel"):
    first_name: str
    last_name: str
    country: str


class MUser(msgspec.Struct):
    user_id: int
    email: str
    active: bool
    score: float
    profile: MProfile
    permissions: list[str]
    tags: list[str]


M_DECODER = msgspec.json.Decoder(MUser)


def v_msgspec(raw):
    return M_DECODER.decode(raw)


# 6. attrs + cattrs ---------------------------------------------------------
@attrs.define(frozen=True)
class AProfile:
    first_name: str = attrs.field(alias="firstName")
    last_name: str = attrs.field(alias="lastName")
    country: str


@attrs.define(frozen=True)
class AUser:
    user_id: int
    email: str
    active: bool
    score: float
    profile: AProfile
    permissions: list[str]
    tags: list[str]


CONV = cattrs.Converter(use_alias=True)


def v_cattrs(raw):
    return CONV.structure(json.loads(raw), AUser)


VARIANTS = {
    "dict (json.loads)": v_dict,
    "dataclass (manual map)": v_dataclass,
    "msgspec Struct": v_msgspec,
    "attrs + cattrs": v_cattrs,
    "TypedDict + TypeAdapter": v_typeddict,
    "Pydantic BaseModel": v_pydantic,
    "Pydantic from dict": v_pydantic_dict,
}


def sanity():
    a = v_dataclass(RAW)
    for name, fn in VARIANTS.items():
        obj = fn(RAW)
        if isinstance(obj, dict):
            uid, first = obj["user_id"], obj["profile"]["firstName"]
        else:
            uid, first = obj.user_id, obj.profile.first_name
        assert (uid, first) == (a.user_id, a.profile.first_name), name


def time_it(fn, number=20_000, repeat=7):
    runs = timeit.repeat(lambda: fn(RAW), number=number, repeat=repeat)
    per_call = [r / number * 1e6 for r in runs[1:]]  # drop warm-up run
    return statistics.median(per_call)


def memory_it(fn, n=50_000):
    gc.collect()
    tracemalloc.start()
    objs = [fn(RAW) for _ in range(n)]
    cur, _ = tracemalloc.get_traced_memory()
    tracemalloc.stop()
    del objs
    return cur / n


if __name__ == "__main__":
    sanity()
    print(f"Python {platform.python_version()} | pydantic {pydantic.VERSION} | "
          f"msgspec {msgspec.__version__} | attrs {attrs.__version__} | cattrs {importlib.metadata.version("cattrs")}")
    print(f"payload {len(RAW)} bytes")
    base = None
    for name, fn in VARIANTS.items():
        us = time_it(fn)
        mem = memory_it(fn)
        base = base or us
        print(f"{name:26s} {us:7.2f} us/decode  {us/base:5.2f}x  {mem:7.0f} B/object")
