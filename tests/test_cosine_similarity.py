"""Unit test for graph_utils._cosine_similarity (the Z1 ranking fix).

graph_utils imports neo4j/dotenv/httpx and constructs a module-level client that
requires NEO4J_PASSWORD. The test stubs those so the pure helper can be imported and
checked offline, with no database or network.
"""

import importlib.util
import pathlib
import sys
import types

import pytest


@pytest.fixture()
def cosine():
    # Stub heavy / env-dependent imports before loading graph_utils.
    for name in ("neo4j", "dotenv", "httpx"):
        sys.modules.setdefault(name, types.ModuleType(name))
    sys.modules["neo4j"].AsyncGraphDatabase = object
    sys.modules["neo4j"].AsyncDriver = object
    sys.modules["dotenv"].load_dotenv = lambda *a, **k: None

    prov = types.ModuleType("agent.providers")
    prov.get_embedding_client = lambda: None
    sys.modules["agent.providers"] = prov

    agent_root = pathlib.Path(__file__).resolve().parent.parent / "agent"
    if "agent" not in sys.modules or not getattr(sys.modules["agent"], "__path__", None):
        pkg = types.ModuleType("agent")
        pkg.__path__ = [str(agent_root)]
        sys.modules["agent"] = pkg

    import os

    os.environ.setdefault("NEO4J_PASSWORD", "test")

    spec = importlib.util.spec_from_file_location(
        "agent.graph_utils_under_test", agent_root / "graph_utils.py"
    )
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod._cosine_similarity


def test_identical_vectors(cosine):
    assert abs(cosine([1, 0], [1, 0]) - 1.0) < 1e-9


def test_orthogonal_vectors(cosine):
    assert abs(cosine([1, 0], [0, 1]) - 0.0) < 1e-9


def test_parallel_vectors_scale_invariant(cosine):
    assert abs(cosine([1, 2, 3], [2, 4, 6]) - 1.0) < 1e-9


def test_empty_and_degenerate_inputs(cosine):
    assert cosine([], [1]) == 0.0
    assert cosine([0, 0], [1, 1]) == 0.0
    assert cosine([1, 2, 3], [1, 2]) == 0.0  # length mismatch
