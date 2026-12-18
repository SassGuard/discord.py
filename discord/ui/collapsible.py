"""
The MIT License (MIT)

Copyright (c) 2015-present Rapptz

Permission is hereby granted, free of charge, to any person obtaining a
copy of this software and associated documentation files (the "Software"),
to deal in the Software without restriction, including without limitation
the rights to use, copy, modify, merge, publish, distribute, sublicense,
and/or sell copies of the Software, and to permit persons to whom the
Software is furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in
all copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS
OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING
FROM, OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER
DEALINGS IN THE SOFTWARE.
"""


from __future__ import annotations

import copy
from typing import TYPE_CHECKING, Any, Dict, Generator, List, Literal, Optional, TypeVar, Union

from .item import Item
from .view import _component_to_item
from ..enums import ComponentType
from ..utils import get as _utils_get

if TYPE_CHECKING:
    from typing_extensions import Self

    from .view import LayoutView
    from .dynamic import DynamicItem
    from ..components import CollapsibleComponent

V = TypeVar('V', bound='LayoutView', covariant=True)

__all__ = (
    'CollapsibleItem',
    'Collapsible',
)

MAX_COLLAPSIBLE_ITEMS = 10


class CollapsibleItem:
    r"""One expandable entry of a :class:`Collapsible`.

    Expanding and collapsing happens on the user's client only; no interaction is sent.

    .. versionadded:: 2.7

    Parameters
    ------------
    \*children: Union[:class:`Item`, :class:`str`]
        What's shown when expanded: :class:`ActionRow`, :class:`Section`, :class:`TextDisplay`,
        :class:`MediaGallery`, :class:`File` or :class:`Separator`. A :class:`str` becomes a
        :class:`TextDisplay`.
    label: :class:`str`
        The text shown for the item, plain text only. Up to 100 characters.
    description: Optional[:class:`str`]
        The text shown below the label, plain text only. Up to 100 characters.
    expanded: :class:`bool`
        Whether the item starts expanded. Defaults to ``False``.
    """

    __slots__ = ('label', 'description', 'expanded', 'children')

    def __init__(
        self,
        *children: Union[Item[Any], str],
        label: str,
        description: Optional[str] = None,
        expanded: bool = False,
    ) -> None:
        from .text_display import TextDisplay

        self.label: str = label
        self.description: Optional[str] = description
        self.expanded: bool = expanded
        self.children: List[Item[Any]] = []
        for child in children:
            if isinstance(child, str):
                child = TextDisplay(child)
            if not isinstance(child, Item):
                raise TypeError(f'expected Item or str not {child.__class__.__name__}')
            if child.type is ComponentType.collapsible:
                raise TypeError('a Collapsible cannot be placed inside another Collapsible')
            self.children.append(child)

    def __repr__(self) -> str:
        return f'<CollapsibleItem label={self.label!r} children={len(self.children)}>'

    def to_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            'label': self.label,
            'expanded': self.expanded,
            'components': [child.to_component_dict() for child in self.children],
        }
        if self.description:
            payload['description'] = self.description
        return payload


class Collapsible(Item[V]):
    r"""Represents a UI collapsible: a list of labelled items users can expand to see what's inside.

    This is a layout component that can only be used on :class:`LayoutView`, at the top
    level or inside a :class:`Container`.

    .. versionadded:: 2.7

    Examples
    --------

    .. code-block:: python3

        details = ui.Collapsible(
            ui.CollapsibleItem('Before: hello\nAfter: goodbye', label='Message content'),
            ui.CollapsibleItem(ui.TextDisplay(audit_text), label='Audit log', description='3 entries'),
        )

    Parameters
    ----------
    \*items: :class:`CollapsibleItem`
        The items, 1 to 10.
    id: Optional[:class:`int`]
        The ID of this component. This must be unique across the view.
    """

    __item_repr_attributes__ = ('items', 'id')

    def __init__(self, *items: CollapsibleItem, id: Optional[int] = None) -> None:
        super().__init__()
        self._items: List[CollapsibleItem] = []
        for item in items:
            self.add_item(item)
        self.id = id

    @property
    def items(self) -> List[CollapsibleItem]:
        """List[:class:`CollapsibleItem`]: The items of this collapsible."""
        return self._items.copy()

    @property
    def children(self) -> List[Item[V]]:
        """List[:class:`Item`]: The components inside every item."""
        return [child for item in self._items for child in item.children]

    @property
    def type(self) -> Literal[ComponentType.collapsible]:
        return ComponentType.collapsible

    @property
    def width(self):
        return 5

    @property
    def _total_count(self) -> int:
        return 1 + len(tuple(self.walk_children()))

    def _is_v2(self) -> bool:
        return True

    def _has_children(self) -> bool:
        return True

    def walk_children(self) -> Generator[Item[V], None, None]:
        """An iterator that recursively walks through every component inside this collapsible."""
        for child in self.children:
            yield child
            if child._has_children():
                yield from child.walk_children()  # type: ignore

    def _update_view(self, view) -> None:
        self._view = view
        for child in self.children:
            child._update_view(view)

    def _swap_item(self, base: Item, new: DynamicItem, custom_id: str) -> None:
        for item in self._items:
            if base in item.children:
                item.children[item.children.index(base)] = new  # type: ignore
                base._detach_view()
                new._update_view(self.view)
                new._parent = self
                return
        raise ValueError

    def content_length(self) -> int:
        """:class:`int`: Returns the total length of all text content in this collapsible."""
        from .text_display import TextDisplay

        return sum(len(item.content) for item in self.walk_children() if isinstance(item, TextDisplay))

    def add_item(self, item: CollapsibleItem) -> Self:
        """Adds an item to this collapsible.

        Raises
        ------
        TypeError
            A :class:`CollapsibleItem` was not passed.
        ValueError
            The collapsible already has 10 items, or the view would exceed 40 components.
        """
        if not isinstance(item, CollapsibleItem):
            raise TypeError(f'expected CollapsibleItem not {item.__class__.__name__}')
        if len(self._items) >= MAX_COLLAPSIBLE_ITEMS:
            raise ValueError(f'a collapsible can hold at most {MAX_COLLAPSIBLE_ITEMS} items')

        if self._view:
            self._view._add_count(sum(child._total_count for child in item.children))
        for child in item.children:
            child._parent = self
            child._update_view(self.view)
        self._items.append(item)
        return self

    def remove_item(self, item: CollapsibleItem) -> Self:
        """Removes an item from this collapsible."""
        try:
            self._items.remove(item)
        except ValueError:
            return self

        if self._view:
            self._view._add_count(-sum(child._total_count for child in item.children))
        for child in item.children:
            child._detach_view()
        return self

    def find_item(self, id: int, /) -> Optional[Item[V]]:
        """Gets a component inside this collapsible with :attr:`Item.id` set as ``id``, or ``None``."""
        return _utils_get(self.walk_children(), id=id)

    def to_component_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            'type': self.type.value,
            'items': [item.to_dict() for item in self._items],
        }
        if self.id is not None:
            payload['id'] = self.id
        return payload

    @classmethod
    def from_component(cls, component: CollapsibleComponent) -> Self:
        self = cls(id=component.id)
        for data in component.items:
            children = [_component_to_item(child, self) for child in data.children]
            self._items.append(
                CollapsibleItem(*children, label=data.label, description=data.description, expanded=data.expanded)
            )
        return self

    def copy(self) -> Self:
        new = copy.copy(self)
        new._items = []
        for item in self._items:
            children = [child.copy() for child in item.children]
            for child in children:
                child._parent = new
            new._items.append(
                CollapsibleItem(*children, label=item.label, description=item.description, expanded=item.expanded)
            )
        new._update_view(self.view)
        return new

    def __deepcopy__(self, memo) -> Self:
        return self.copy()
