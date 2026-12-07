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
from typing import TYPE_CHECKING, Any, Dict, Literal, Optional, Tuple, TypeVar, Union

import os

from ..colour import Colour
from ..utils import MISSING
from ..components import ColorPickerComponent
from ..enums import ComponentType
from .item import Item

if TYPE_CHECKING:
    from typing_extensions import Self

    from ..interactions import Interaction
    from ..types.interactions import (
        ModalSubmitColorPickerInteractionData as ModalSubmitColorPickerInteractionDataPayload,
    )
    from ..types.components import ColorPickerComponent as ColorPickerComponentPayload
    from .view import BaseView
    from ..app_commands.namespace import ResolveKey


# fmt: off
__all__ = (
    'ColorPicker',
)
# fmt: on

V = TypeVar('V', bound='BaseView', covariant=True)


def _to_int(value: Optional[Union[int, Colour]]) -> Optional[int]:
    if value is None:
        return None
    if isinstance(value, Colour):
        return value.value
    if isinstance(value, int):
        return value
    raise TypeError(f'expected int or Colour not {value.__class__.__name__}')


class ColorPicker(Item[V]):
    """Represents a color picker component within a modal that can only be used in :class:`Label`.

    .. versionadded:: 2.7

    Parameters
    ------------
    id: Optional[:class:`int`]
        The ID of the component. This must be unique across the view.
    custom_id: Optional[:class:`str`]
        The custom ID of the component.
    required: :class:`bool`
        Whether a color must be picked before the modal can be submitted.
        Defaults to ``True``.
    default: Optional[Union[:class:`int`, :class:`discord.Colour`]]
        The color the picker starts on.
    """

    __item_repr_attributes__: Tuple[str, ...] = (
        'id',
        'custom_id',
        'required',
        'default',
    )

    def __init__(
        self,
        *,
        custom_id: str = MISSING,
        required: bool = True,
        default: Optional[Union[int, Colour]] = None,
        id: Optional[int] = None,
    ) -> None:
        super().__init__()
        self._provided_custom_id = custom_id is not MISSING
        custom_id = os.urandom(16).hex() if custom_id is MISSING else custom_id
        if not isinstance(custom_id, str):
            raise TypeError(f'expected custom_id to be str not {custom_id.__class__.__name__}')

        self._underlying: ColorPickerComponent = ColorPickerComponent._raw_construct(
            id=id,
            custom_id=custom_id,
            required=required,
            default=_to_int(default),
        )
        self.id = id
        self._value: Optional[int] = self._underlying.default

    @property
    def id(self) -> Optional[int]:
        """Optional[:class:`int`]: The ID of this component."""
        return self._underlying.id

    @id.setter
    def id(self, value: Optional[int]) -> None:
        self._underlying.id = value

    @property
    def value(self) -> Optional[int]:
        """Optional[:class:`int`]: The RGB integer the user picked, or ``None`` if they picked nothing."""
        return self._value

    @property
    def colour(self) -> Optional[Colour]:
        """Optional[:class:`discord.Colour`]: The picked color as a :class:`discord.Colour`."""
        return Colour(self._value) if self._value is not None else None

    color = colour

    @property
    def custom_id(self) -> str:
        """:class:`str`: The ID of the component that gets received during an interaction."""
        return self._underlying.custom_id

    @custom_id.setter
    def custom_id(self, value: str) -> None:
        if not isinstance(value, str):
            raise TypeError('custom_id must be a str')

        self._underlying.custom_id = value
        self._provided_custom_id = True

    @property
    def type(self) -> Literal[ComponentType.color_picker]:
        """:class:`.ComponentType`: The type of this component."""
        return ComponentType.color_picker

    @property
    def required(self) -> bool:
        """:class:`bool`: Whether a color must be picked before the modal can be submitted."""
        return self._underlying.required

    @required.setter
    def required(self, value: bool) -> None:
        self._underlying.required = bool(value)

    @property
    def default(self) -> Optional[int]:
        """Optional[:class:`int`]: The RGB integer the picker starts on."""
        return self._underlying.default

    @default.setter
    def default(self, value: Optional[Union[int, Colour]]) -> None:
        self._underlying.default = _to_int(value)

    @property
    def width(self) -> int:
        return 5

    def to_component_dict(self) -> ColorPickerComponentPayload:
        return self._underlying.to_dict()

    def _refresh_component(self, component: ColorPickerComponent) -> None:
        self._underlying = component

    def _handle_submit(
        self, interaction: Interaction, data: ModalSubmitColorPickerInteractionDataPayload, resolved: Dict[ResolveKey, Any]
    ) -> None:
        value = data.get('value')
        # Payload shape isn't documented yet; accept an int, a numeric string or a hex string.
        if isinstance(value, str):
            value = int(value.lstrip('#'), 16) if value.startswith('#') else int(value)
        self._value = value

    @classmethod
    def from_component(cls, component: ColorPickerComponent) -> Self:
        return cls(
            id=component.id,
            custom_id=component.custom_id,
            required=component.required,
            default=component.default,
        )

    def is_dispatchable(self) -> bool:
        return False
