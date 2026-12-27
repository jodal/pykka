from __future__ import annotations

import logging
from typing import TYPE_CHECKING, Any, NamedTuple

import pykka

if TYPE_CHECKING:
    from pykka._types import AttrPath

logger = logging.getLogger("pykka")


class AttrInfo(NamedTuple):
    callable: bool
    traversable: bool


def introspect_attrs(
    *,
    root: Any,
    proxy: pykka.ActorProxy[Any],
) -> dict[AttrPath, AttrInfo]:
    """Introspects the actor's attributes."""
    result: dict[AttrPath, AttrInfo] = {}
    attr_paths_to_visit: list[AttrPath] = [(attr_name,) for attr_name in dir(root)]

    while attr_paths_to_visit:
        attr_path = attr_paths_to_visit.pop(0)

        if attr_path[-1].startswith("_"):
            # Attribute names starting with _ are considered private and are
            # not exposed via ActorProxy.
            continue

        attr = get_attr_from_parent(root, attr_path)

        # Keep `proxy` first to use its `__eq__` method instead of `attr`'s
        # unknown implementation.
        if proxy == attr:
            logger.warning(
                f"{root} attribute {'.'.join(attr_path)!r} "
                f"is a proxy to itself. "
                f"Consider making it private "
                f"by renaming it to {'_' + attr_path[-1]!r}."
            )
            continue

        if isinstance(attr, pykka.ActorProxy):
            # Looking up the traversable markers on a proxy would introspect the
            # actor behind it, and never end if two actors have proxies to each
            # other.
            result[attr_path] = AttrInfo(callable=False, traversable=False)
            continue

        attr_info = AttrInfo(
            callable=callable(attr),
            traversable=(
                getattr(attr, "_pykka_traversable", False) is True
                or getattr(attr, "pykka_traversable", False) is True
            ),
        )
        result[attr_path] = attr_info

        if attr_info.traversable:
            attr_paths_to_visit.extend(
                [(*attr_path, attr_name) for attr_name in dir(attr)]
            )

    return result


def get_attr_from_parent(
    root: Any,
    attr_path: AttrPath,
) -> Any:
    """Get attribute information from `__dict__` on the parent."""
    parent = get_attr_directly(root, attr_path[:-1])
    attr_name = attr_path[-1]

    if hasattr(parent, "__dict__") and attr_name in parent.__dict__:
        return parent.__dict__[attr_name]
    for cls in parent.__class__.mro():
        if attr_name in cls.__dict__:
            return cls.__dict__[attr_name]

    msg = f"type object {parent.__class__.__name__!r} has no attribute {attr_name!r}"
    raise AttributeError(msg)


def get_attr_directly(
    root: Any,
    attr_path: AttrPath,
) -> Any:
    """Traverses the path and returns the attribute at the end of the path."""
    attr = root
    for attr_name in attr_path:
        attr = getattr(attr, attr_name)
    return attr
