from __future__ import annotations

import pytest

from pykka._introspection import get_attr_from_parent


class Base:
    base_only = "base"
    overridden = "base"
    set_on_instance = "base"


class Child(Base):
    overridden = "child"
    set_on_instance = "child"

    def __init__(self) -> None:
        self.set_on_instance = "instance"

    @property
    def prop(self) -> str:
        raise AssertionError


@pytest.mark.parametrize(
    ("attr_name", "expected"),
    [
        ("base_only", "base"),
        ("overridden", "child"),
        ("set_on_instance", "instance"),
    ],
)
def test_get_attr_from_parent_uses_most_specific_value(
    attr_name: str,
    expected: str,
) -> None:
    assert get_attr_from_parent(Child(), (attr_name,)) == expected


def test_get_attr_from_parent_does_not_evaluate_properties() -> None:
    assert get_attr_from_parent(Child(), ("prop",)) is Child.__dict__["prop"]


def test_get_attr_from_parent_raises_if_attr_is_missing() -> None:
    with pytest.raises(
        AttributeError,
        match=r"^type object 'Child' has no attribute 'missing'$",
    ):
        get_attr_from_parent(Child(), ("missing",))
