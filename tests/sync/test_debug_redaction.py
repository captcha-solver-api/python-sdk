"""Security regression tests for diagnostic JSON serialization."""

import copy
import json

import pytest

from captcha_solver_api._debug import _json


class SensitiveValue:
    def __repr__(self):
        return "synthetic-secret"


@pytest.mark.parametrize("value", [b"synthetic-secret", {"synthetic-secret"}, SensitiveValue()])
def test_unsupported_values_do_not_expose_their_representation(value):
    rendered = _json({"detail": value})

    assert "synthetic-secret" not in rendered
    assert json.loads(rendered) == {"detail": "[unsupported value]"}


@pytest.mark.parametrize("value", [None, True, False, 0, 42, 1.5, "ordinary text"])
def test_json_scalars_are_preserved(value):
    assert json.loads(_json(value)) == value


def test_nested_secrets_are_masked_without_mutating_the_payload():
    payload = {
        "items": [
            {"ClIeNtKeY": "nested-api-secret", "ProxyPassword": "nested-proxy-secret"},
            ({"cookies": "nested-cookie-secret", "attempt": 2},),
        ],
        "public": "visible",
    }
    original = copy.deepcopy(payload)

    rendered = _json(payload)
    result = json.loads(rendered)

    assert "nested-api-secret" not in rendered
    assert "nested-proxy-secret" not in rendered
    assert "nested-cookie-secret" not in rendered
    assert result == {
        "items": [
            {"ClIeNtKeY": "[MASKED]", "ProxyPassword": "[MASKED]"},
            [{"cookies": "[MASKED]", "attempt": 2}],
        ],
        "public": "visible",
    }
    assert payload == original
