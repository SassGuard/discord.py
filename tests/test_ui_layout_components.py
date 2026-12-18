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

import discord
import pytest
from discord import ui
from discord.ui.view import ViewStore, _component_to_item


def _moderation_menu():
    return ui.OverflowMenu(
        ui.OverflowMenuGroup(
            ui.MenuActionItem(label='Kick', custom_id='kick'),
            ui.MenuActionItem(label='Ban', custom_id='ban', style=discord.MenuActionItemStyle.danger),
            label='More actions',
        ),
        ui.MenuActionItem(label='History', url='https://example.com/history'),
    )


@pytest.mark.asyncio
async def test_overflow_menu_payload():
    row = ui.ActionRow(ui.Button(label='Warn', custom_id='warn'), _moderation_menu())
    menu = row.to_component_dict()['components'][1]

    assert menu == {
        'type': 25,
        'groups': [
            {
                'label': 'More actions',
                'components': [
                    {'type': 26, 'label': 'Kick', 'style': 1, 'disabled': False, 'custom_id': 'kick'},
                    {'type': 26, 'label': 'Ban', 'style': 2, 'disabled': False, 'custom_id': 'ban'},
                ],
            },
            {'components': [{'type': 26, 'label': 'History', 'style': 3, 'disabled': False, 'url': 'https://example.com/history'}]},
        ],
    }


@pytest.mark.asyncio
async def test_overflow_menu_item_limit():
    items = [ui.MenuActionItem(label=str(i)) for i in range(9)]
    with pytest.raises(ValueError):
        ui.OverflowMenu(*items)

    with pytest.raises(TypeError):
        ui.MenuActionItem(label='x', custom_id='a', url='https://example.com')


@pytest.mark.asyncio
async def test_overflow_menu_items_are_dispatchable():
    view = ui.LayoutView(timeout=None)
    view.add_item(ui.ActionRow(ui.Button(label='Warn', custom_id='warn'), _moderation_menu()))
    view.add_item(ui.Section('Member', accessory=_moderation_menu()))

    # 2 rows/sections + button + text + 2 menus with 3 items each
    assert view.total_children_count == 12

    store = ViewStore(None)  # type: ignore
    store.add_view(view)
    keys = store._views[None].keys()
    assert (26, 'kick') in keys
    assert (26, 'ban') in keys
    assert (2, 'warn') in keys

    kick = store._views[None][(26, 'kick')]
    assert kick.view is view
    assert isinstance(kick.parent, ui.OverflowMenu)


@pytest.mark.asyncio
async def test_overflow_menu_round_trip():
    payload = ui.ActionRow(_moderation_menu()).to_component_dict()
    component = discord.components._component_factory(payload)
    menu = component.children[0]

    assert isinstance(menu, discord.OverflowMenuComponent)
    assert [c.custom_id for c in menu.children] == ['kick', 'ban', None]
    assert menu.groups[0].label == 'More actions'

    item = _component_to_item(component)
    assert item.to_component_dict() == payload


@pytest.mark.asyncio
async def test_collapsible_payload():
    collapsible = ui.Collapsible(
        ui.CollapsibleItem('Before: hi\nAfter: bye', label='Message', description='edited', expanded=True),
        ui.CollapsibleItem(ui.ActionRow(ui.Button(label='Revert', custom_id='revert')), label='Actions'),
    )
    view = ui.LayoutView(timeout=None)
    view.add_item(ui.Container(collapsible))

    data = view.to_components()[0]['components'][0]
    assert data['type'] == 24
    assert data['items'][0] == {
        'label': 'Message',
        'expanded': True,
        'description': 'edited',
        'components': [{'type': 10, 'content': 'Before: hi\nAfter: bye'}],
    }
    assert data['items'][1]['components'][0]['components'][0]['custom_id'] == 'revert'

    store = ViewStore(None)  # type: ignore
    store.add_view(view)
    assert (2, 'revert') in store._views[None]


@pytest.mark.asyncio
async def test_collapsible_rejects_nesting_and_limits():
    with pytest.raises(TypeError):
        ui.CollapsibleItem(ui.Collapsible(), label='nested')

    items = [ui.CollapsibleItem('x', label=str(i)) for i in range(11)]
    with pytest.raises(ValueError):
        ui.Collapsible(*items)


@pytest.mark.asyncio
async def test_collapsible_round_trip():
    original = ui.Collapsible(ui.CollapsibleItem('text', ui.Separator(), label='A'), id=7)
    payload = original.to_component_dict()

    component = discord.components._component_factory(payload)
    assert isinstance(component, discord.CollapsibleComponent)
    assert component.to_dict()['items'][0]['label'] == 'A'

    item = _component_to_item(component)
    assert isinstance(item, ui.Collapsible)
    assert item.to_component_dict() == payload


@pytest.mark.asyncio
async def test_thumbnail_size():
    thumb = ui.Thumbnail('https://example.com/a.png', size=discord.ThumbnailSize.small)
    assert thumb.to_component_dict()['size'] == 4
    assert 'size' not in ui.Thumbnail('https://example.com/a.png').to_component_dict()

    component = discord.components._component_factory(thumb.to_component_dict())
    assert component.size is discord.ThumbnailSize.small
    assert component.to_dict()['size'] == 4
    assert ui.Thumbnail.from_component(component).size is discord.ThumbnailSize.small
