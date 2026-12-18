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
import os
from typing import TYPE_CHECKING, Any, Dict, Generator, List, Literal, Optional, TypeVar, Union

from .item import Item, _ItemCallback
from ..enums import ComponentType, MenuActionItemStyle
from ..partial_emoji import PartialEmoji, _EmojiTag
from ..components import (
    MenuActionItemComponent,
    OverflowMenuComponent,
)

if TYPE_CHECKING:
    from typing_extensions import Self

    from .view import LayoutView
    from .dynamic import DynamicItem
    from ..emoji import Emoji

V = TypeVar('V', bound='LayoutView', covariant=True)

__all__ = (
    'MenuActionItem',
    'OverflowMenuGroup',
    'OverflowMenu',
)

MAX_MENU_ITEMS = 8


class MenuActionItem(Item[V]):
    """Represents a single action inside an :class:`OverflowMenu`.

    Clicking it sends an interaction like a :class:`Button` does, unless it
    is a link item. Override :meth:`callback` or assign one to handle it.

    .. versionadded:: 2.7

    Parameters
    ------------
    label: :class:`str`
        The text shown on the item. Up to 80 characters.
    custom_id: Optional[:class:`str`]
        The ID received during an interaction. Generated when left out,
        unless ``url`` is given.
    style: :class:`discord.MenuActionItemStyle`
        The style of the item. Forced to :attr:`MenuActionItemStyle.link` when ``url`` is given.
    description: Optional[:class:`str`]
        The text shown below the label. Up to 100 characters.
    url: Optional[:class:`str`]
        The URL a link item opens. Can't be combined with ``custom_id``.
    emoji: Optional[Union[:class:`.PartialEmoji`, :class:`.Emoji`, :class:`str`]]
        The emoji of the item.
    disabled: :class:`bool`
        Whether the item is disabled.
    id: Optional[:class:`int`]
        The ID of this component. This must be unique across the view.
    """

    __item_repr_attributes__ = (
        'label',
        'style',
        'custom_id',
        'url',
        'disabled',
        'id',
    )

    def __init__(
        self,
        *,
        label: str,
        custom_id: Optional[str] = None,
        style: MenuActionItemStyle = MenuActionItemStyle.default,
        description: Optional[str] = None,
        url: Optional[str] = None,
        emoji: Optional[Union[str, Emoji, PartialEmoji]] = None,
        disabled: bool = False,
        id: Optional[int] = None,
    ) -> None:
        super().__init__()
        if custom_id is not None and url is not None:
            raise TypeError('cannot mix both url and custom_id with MenuActionItem')
        if custom_id is not None and not isinstance(custom_id, str):
            raise TypeError(f'expected custom_id to be str not {custom_id.__class__.__name__}')

        self._provided_custom_id = custom_id is not None
        if url is not None:
            style = MenuActionItemStyle.link
        elif custom_id is None:
            custom_id = os.urandom(16).hex()

        self._underlying: MenuActionItemComponent = MenuActionItemComponent._raw_construct(
            label=label,
            custom_id=custom_id,
            style=style,
            description=description,
            url=url,
            emoji=_to_partial_emoji(emoji),
            disabled=disabled,
            id=id,
        )

    @property
    def id(self) -> Optional[int]:
        """Optional[:class:`int`]: The ID of this component."""
        return self._underlying.id

    @id.setter
    def id(self, value: Optional[int]) -> None:
        self._underlying.id = value

    @property
    def label(self) -> str:
        """:class:`str`: The text shown on the item."""
        return self._underlying.label

    @label.setter
    def label(self, value: str) -> None:
        self._underlying.label = str(value)

    @property
    def style(self) -> MenuActionItemStyle:
        """:class:`discord.MenuActionItemStyle`: The style of the item."""
        return self._underlying.style

    @style.setter
    def style(self, value: MenuActionItemStyle) -> None:
        self._underlying.style = value

    @property
    def custom_id(self) -> Optional[str]:
        """Optional[:class:`str`]: The ID received during an interaction. ``None`` for link items."""
        return self._underlying.custom_id

    @custom_id.setter
    def custom_id(self, value: Optional[str]) -> None:
        if value is not None and not isinstance(value, str):
            raise TypeError('custom_id must be None or str')
        self._underlying.custom_id = value
        self._provided_custom_id = value is not None

    @property
    def url(self) -> Optional[str]:
        """Optional[:class:`str`]: The URL a link item opens."""
        return self._underlying.url

    @url.setter
    def url(self, value: Optional[str]) -> None:
        if value is not None and not isinstance(value, str):
            raise TypeError('url must be None or str')
        self._underlying.url = value

    @property
    def description(self) -> Optional[str]:
        """Optional[:class:`str`]: The text shown below the label."""
        return self._underlying.description

    @description.setter
    def description(self, value: Optional[str]) -> None:
        self._underlying.description = value

    @property
    def emoji(self) -> Optional[PartialEmoji]:
        """Optional[:class:`.PartialEmoji`]: The emoji of the item."""
        return self._underlying.emoji

    @emoji.setter
    def emoji(self, value: Optional[Union[str, Emoji, PartialEmoji]]) -> None:
        self._underlying.emoji = _to_partial_emoji(value)

    @property
    def disabled(self) -> bool:
        """:class:`bool`: Whether the item is disabled."""
        return self._underlying.disabled

    @disabled.setter
    def disabled(self, value: bool) -> None:
        self._underlying.disabled = bool(value)

    @property
    def type(self) -> Literal[ComponentType.menu_action_item]:
        return ComponentType.menu_action_item

    def _is_v2(self) -> bool:
        return True

    def is_dispatchable(self) -> bool:
        return self.custom_id is not None

    def is_persistent(self) -> bool:
        if self.style is MenuActionItemStyle.link:
            return self.url is not None
        return super().is_persistent()

    def _refresh_component(self, component: MenuActionItemComponent) -> None:
        self._underlying = component

    def to_component_dict(self) -> Dict[str, Any]:
        return self._underlying.to_dict()  # type: ignore

    @classmethod
    def from_component(cls, component: MenuActionItemComponent) -> Self:
        return cls(
            label=component.label,
            custom_id=component.custom_id,
            style=component.style,
            description=component.description,
            url=component.url,
            emoji=component.emoji,
            disabled=component.disabled,
            id=component.id,
        )

    def copy(self) -> Self:
        new = copy.copy(self)
        custom_id = self.custom_id
        if custom_id is not None and not self._provided_custom_id:
            custom_id = os.urandom(16).hex()

        new._underlying = MenuActionItemComponent._raw_construct(
            label=self.label,
            custom_id=custom_id,
            style=self.style,
            description=self.description,
            url=self.url,
            emoji=self.emoji,
            disabled=self.disabled,
            id=self.id,
        )
        if isinstance(new.callback, _ItemCallback):
            new.callback.item = new
        new._update_view(self.view)
        return new

    def __deepcopy__(self, memo) -> Self:
        return self.copy()


def _to_partial_emoji(emoji: Optional[Union[str, Emoji, PartialEmoji]]) -> Optional[PartialEmoji]:
    if emoji is None:
        return None
    if isinstance(emoji, str):
        return PartialEmoji.from_str(emoji)
    if isinstance(emoji, _EmojiTag):
        return emoji._to_partial()
    raise TypeError(f'expected emoji to be str, Emoji, or PartialEmoji not {emoji.__class__.__name__}')


class OverflowMenuGroup:
    """A group of :class:`MenuActionItem` inside an :class:`OverflowMenu`, with an optional header.

    .. versionadded:: 2.7

    Parameters
    ------------
    \\*items: :class:`MenuActionItem`
        The items in this group.
    label: Optional[:class:`str`]
        The header shown above the group. Up to 80 characters.
    """

    __slots__ = ('label', 'items')

    def __init__(self, *items: MenuActionItem[Any], label: Optional[str] = None) -> None:
        for item in items:
            if not isinstance(item, MenuActionItem):
                raise TypeError(f'expected MenuActionItem not {item.__class__.__name__}')
        self.label: Optional[str] = label
        self.items: List[MenuActionItem[Any]] = list(items)

    def __repr__(self) -> str:
        return f'<OverflowMenuGroup label={self.label!r} items={len(self.items)}>'

    def to_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {'components': [item.to_component_dict() for item in self.items]}
        if self.label:
            payload['label'] = self.label
        return payload


class OverflowMenu(Item[V]):
    """Represents a UI overflow menu: a button that opens a menu of up to 8 :class:`MenuActionItem`.

    It can go in an :class:`ActionRow` next to buttons, or be a :class:`Section`'s
    accessory. Only usable on a :class:`LayoutView`.

    .. versionadded:: 2.7

    Examples
    --------

    .. code-block:: python3

        menu = ui.OverflowMenu(
            ui.OverflowMenuGroup(
                ui.MenuActionItem(label='Kick', custom_id='kick'),
                ui.MenuActionItem(label='Ban', custom_id='ban', style=discord.MenuActionItemStyle.danger),
                label='More actions',
            ),
            ui.MenuActionItem(label='Docs', url='https://example.com'),
        )

    Parameters
    ----------
    \\*groups: Union[:class:`OverflowMenuGroup`, :class:`MenuActionItem`]
        The groups of the menu. Consecutive bare items are put in one group without a header.
    id: Optional[:class:`int`]
        The ID of this component. This must be unique across the view.
    """

    __item_repr_attributes__ = ('groups', 'id')

    def __init__(self, *groups: Union[OverflowMenuGroup, MenuActionItem[Any]], id: Optional[int] = None) -> None:
        super().__init__()
        self._groups: List[OverflowMenuGroup] = []
        loose: List[MenuActionItem[Any]] = []
        for group in groups:
            if isinstance(group, MenuActionItem):
                loose.append(group)
                continue
            if loose:
                self.add_group(OverflowMenuGroup(*loose))
                loose = []
            self.add_group(group)
        if loose:
            self.add_group(OverflowMenuGroup(*loose))
        self.id = id

    @property
    def groups(self) -> List[OverflowMenuGroup]:
        """List[:class:`OverflowMenuGroup`]: The groups of this menu."""
        return self._groups.copy()

    @property
    def items(self) -> List[MenuActionItem[V]]:
        """List[:class:`MenuActionItem`]: Every item in the menu, across all groups."""
        return [item for group in self._groups for item in group.items]

    @property
    def type(self) -> Literal[ComponentType.overflow_menu]:
        return ComponentType.overflow_menu

    @property
    def _total_count(self) -> int:
        return 1 + len(self.items)

    def _is_v2(self) -> bool:
        return True

    def _has_children(self) -> bool:
        return True

    def walk_children(self) -> Generator[MenuActionItem[V], None, None]:
        """An iterator over every :class:`MenuActionItem` in this menu."""
        yield from self.items

    def _update_view(self, view) -> None:
        self._view = view
        for item in self.items:
            item._update_view(view)

    def _swap_item(self, base: Item, new: DynamicItem, custom_id: str) -> None:
        for group in self._groups:
            if base in group.items:
                group.items[group.items.index(base)] = new  # type: ignore
                base._detach_view()
                new._update_view(self.view)
                new._parent = self
                return
        raise ValueError

    def add_group(self, group: OverflowMenuGroup) -> Self:
        """Adds a group to this menu.

        Raises
        ------
        TypeError
            An :class:`OverflowMenuGroup` was not passed.
        ValueError
            The menu would have more than 8 items.
        """
        if not isinstance(group, OverflowMenuGroup):
            raise TypeError(f'expected OverflowMenuGroup not {group.__class__.__name__}')
        if len(self.items) + len(group.items) > MAX_MENU_ITEMS:
            raise ValueError(f'an overflow menu can hold at most {MAX_MENU_ITEMS} items')

        if self._view:
            self._view._add_count(len(group.items))
        for item in group.items:
            item._parent = self
            item._update_view(self.view)
        self._groups.append(group)
        return self

    def to_component_dict(self) -> Dict[str, Any]:
        payload: Dict[str, Any] = {
            'type': self.type.value,
            'groups': [group.to_dict() for group in self._groups],
        }
        if self.id is not None:
            payload['id'] = self.id
        return payload

    @classmethod
    def from_component(cls, component: OverflowMenuComponent) -> Self:
        groups = [
            OverflowMenuGroup(*(MenuActionItem.from_component(c) for c in group.children), label=group.label)
            for group in component.groups
        ]
        return cls(*groups, id=component.id)

    def copy(self) -> Self:
        new = copy.copy(self)
        new._groups = []
        for group in self._groups:
            items = [item.copy() for item in group.items]
            for item in items:
                item._parent = new
            new._groups.append(OverflowMenuGroup(*items, label=group.label))
        new._update_view(self.view)
        return new

    def __deepcopy__(self, memo) -> Self:
        return self.copy()
