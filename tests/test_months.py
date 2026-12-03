"""Month picker, the "valgt måned" sensor and the archive of closed months."""

from datetime import timedelta

import pytest
from homeassistant.exceptions import ServiceValidationError
from pytest_homeassistant_custom_component.common import async_fire_time_changed

from custom_components.clever_energitillaeg.const import DOMAIN

from .conftest import body, local, month_records
from .test_integration import ENERGY, at, setup
from .test_public import COST, DIFF, WITH, WITHOUT, add, state, two_months

SELECT = "select.clever_energitillaeg_maaned"
MONTH = "sensor.clever_energitillaeg_valgt_maaned"


def meters(hass, kwh="189.574", last_kwh="264.206", cost="100", last_cost="310.25", month=11):
    reset = f"2026-{month - 1:02d}-{31 if month == 11 else 30}T23:00:00+00:00"
    hass.states.async_set(
        ENERGY, kwh, {"unit_of_measurement": "kWh", "last_reset": reset, "last_period": last_kwh}
    )
    hass.states.async_set(
        COST, cost, {"unit_of_measurement": "DKK", "last_reset": reset, "last_period": last_cost}
    )


async def pick(hass, month):
    await hass.services.async_call(
        "select", "select_option", {"entity_id": SELECT, "option": month}, blocking=True
    )
    await hass.async_block_till_done()


def attrs(hass):
    return hass.states.get(MONTH).attributes


async def start(hass, http):
    meters(hass)
    entry = await setup(hass, http, two_months(), energy_entity=ENERGY, home_cost_entity=COST)
    await add(hass, kwh=80, pris=320, dato="2026-10-20", note="Tur")
    await add(hass, kwh=20, pris=90, dato="2026-11-03")
    await hass.async_block_till_done()
    return entry


async def test_defaults_to_current_month(hass, dk_time, http):
    await start(hass, http)
    sel = hass.states.get(SELECT)
    assert sel.state == "2026-11" and sel.attributes["options"] == ["2026-10", "2026-11"]
    a = attrs(hass)
    assert state(hass, MONTH) == "2026-11" and a["maaned_navn"] == "november 2026"
    assert a["type"] == "indevaerende" and a["foreloebig"] is True
    assert a["er_nyeste"] is True and a["er_aeldste"] is False
    assert a["maaneder"] == ["2026-10", "2026-11"]
    assert a["sats"] == 1.59 and len(a["dage"]) == 7 and a["dage"][-1]["sats"] == 1.59
    assert a["grundsats"] == 0.89 and a["landsgennemsnit"] == 2.4843
    assert a["hjemme_kwh"] == 189.574 and a["offentlig_kwh"] == 20.0
    assert a["hjemme_energitillaeg"] == round(1.59 * 189.574, 2)
    assert a["offentlig_betalt"] == 90.0 and a["offentlig_energitillaeg"] == 31.8
    assert a["offentlig_besparelse_med_clever"] == 58.2
    assert [c["kwh"] for c in a["ladninger"]] == [20.0]
    # Same figures as the per-month comparison sensors.
    assert str(a["med_clever"]) == state(hass, WITH)
    assert str(a["uden_clever"]) == state(hass, WITHOUT)
    assert str(a["forskel"]) == state(hass, DIFF) and a["mangler"] is None


async def test_browse_to_last_month(hass, dk_time, http):
    await start(hass, http)
    await pick(hass, "2026-10")
    a = attrs(hass)
    assert state(hass, SELECT) == "2026-10" and state(hass, MONTH) == "2026-10"
    assert a["type"] == "sidste" and a["foreloebig"] is False
    assert a["er_aeldste"] is True and a["er_nyeste"] is False
    assert a["sats"] == 0.62 and len(a["dage"]) == 31
    assert a["hjemme_kwh"] == 264.206 and a["hjemmeladning_pris"] == 310.25
    assert a["ladninger"][0]["note"] == "Tur" and a["offentlig_betalt"] == 320.0
    assert str(a["med_clever"]) == state(hass, WITH + "_sidste_maaned")
    assert str(a["uden_clever"]) == state(hass, WITHOUT + "_sidste_maaned")
    assert str(a["forskel"]) == state(hass, DIFF + "_sidste_maaned")
    await pick(hass, "2026-11")
    assert state(hass, MONTH) == "2026-11" and attrs(hass)["type"] == "indevaerende"


async def test_unknown_month_rejected(hass, dk_time, http):
    await start(hass, http)
    with pytest.raises(ServiceValidationError):
        await pick(hass, "2026-01")
    assert state(hass, MONTH) == "2026-11"


async def test_last_month_is_archived_and_kept_after_month_change(
    hass, freezer, http, hass_storage
):
    await hass.config.async_set_time_zone("Europe/Copenhagen")
    freezer.move_to(local(2026, 11, 30, 20, 0))
    entry = await start(hass, http)
    await pick(hass, "2026-10")
    october = dict(attrs(hass))
    async_fire_time_changed(hass, local(2026, 11, 30, 20, 0) + timedelta(seconds=5))
    await hass.async_block_till_done()
    stored = hass_storage[f"{DOMAIN}.{entry.entry_id}.maaneder"]["data"]["maaneder"]
    assert list(stored) == ["2026-10"] and stored["2026-10"]["sats"] == 0.62
    assert stored["2026-10"]["hjemme_kwh"] == 264.206 and len(stored["2026-10"]["dage"]) == 31

    # December: the utility meters now remember November, and Energinet is asked for Nov + Dec.
    http.respond(body(month_records("2026-11")))
    meters(hass, kwh="5", last_kwh="700", cost="9", last_cost="1400", month=12)
    await at(hass, freezer, local(2026, 12, 1, 0, 5))
    assert hass.states.get(SELECT).attributes["options"] == ["2026-10", "2026-11", "2026-12"]
    # The chosen month stays October, now from the archive, with the same figures.
    a = attrs(hass)
    assert state(hass, MONTH) == "2026-10" and a["type"] == "arkiv"
    for key in ("sats", "hjemme_kwh", "hjemmeladning_pris", "med_clever", "uden_clever", "forskel"):
        assert a[key] == october[key], key
    assert len(a["dage"]) == 31 and a["mangler"] is None
    # A charge entered afterwards for the archived month still counts.
    await add(hass, kwh=10, pris=40, dato="2026-10-25")
    await hass.async_block_till_done()
    a = attrs(hass)
    assert a["offentlig_kwh"] == 90.0 and a["uden_clever"] == round(310.25 + 360, 2)
    assert a["med_clever"] == round(849 + round(0.62 * (264.206 + 90), 2), 2)
    # November became last month and is archived too.
    await pick(hass, "2026-11")
    a = attrs(hass)
    assert a["type"] == "sidste" and a["hjemme_kwh"] == 700.0 and a["hjemmeladning_pris"] == 1400.0
    assert sorted(entry.runtime_data.archive.months) == ["2026-10", "2026-11"]

    # After a reload the picker is back on the current month and the archive is still there.
    async_fire_time_changed(hass, local(2026, 12, 1, 0, 7))
    await hass.async_block_till_done()
    http.respond(body(month_records("2026-11")))
    assert await hass.config_entries.async_reload(entry.entry_id)
    await hass.async_block_till_done()
    assert state(hass, MONTH) == "2026-12"
    await pick(hass, "2026-10")
    assert attrs(hass)["sats"] == 0.62 and attrs(hass)["med_clever"] == a_med(264.206 + 90)


def a_med(kwh):
    return round(849 + round(0.62 * kwh, 2), 2)


async def test_current_month_selection_follows_the_calendar(hass, freezer, http):
    await hass.config.async_set_time_zone("Europe/Copenhagen")
    freezer.move_to(local(2026, 11, 30, 20, 0))
    await start(hass, http)
    await pick(hass, "2026-10")
    await pick(hass, "2026-11")
    http.respond(body(month_records("2026-11")))
    await at(hass, freezer, local(2026, 12, 1, 0, 5))
    assert state(hass, SELECT) == "2026-12" and state(hass, MONTH) == "2026-12"
    a = attrs(hass)
    # No complete December day in the data yet: no rate, never 0.
    assert a["sats"] is None and a["med_clever"] is None and a["dage"] == []
    assert a["offentlig_kwh"] == 0


async def test_month_with_only_public_charging_and_gap(hass, dk_time, http):
    await start(hass, http)
    await add(hass, kwh=30, pris=120, dato="2026-08-15")
    await hass.async_block_till_done()
    assert hass.states.get(SELECT).attributes["options"] == [
        "2026-08",
        "2026-09",
        "2026-10",
        "2026-11",
    ]
    await pick(hass, "2026-08")
    a = attrs(hass)
    assert a["type"] == "arkiv" and a["mangler"] == "maaned_ikke_gemt"
    assert a["offentlig_kwh"] == 30.0 and a["offentlig_betalt"] == 120.0
    assert a["sats"] is None and a["med_clever"] is None and a["offentlig_energitillaeg"] is None
    await pick(hass, "2026-09")
    assert attrs(hass)["offentlig_kwh"] == 0 and attrs(hass)["ladninger"] == []


async def test_missing_home_cost_does_not_erase_archived_cost(hass, dk_time, http):
    entry = await start(hass, http)
    archive = entry.runtime_data.archive
    assert archive.months["2026-10"]["hjemmeladning_pris"] == 310.25
    hass.states.async_set(COST, "unavailable")
    await hass.async_block_till_done()
    assert archive.months["2026-10"]["hjemmeladning_pris"] == 310.25
    await pick(hass, "2026-10")
    assert attrs(hass)["mangler"] == "hjemmepris_utilgaengelig"  # live last month, not the archive
