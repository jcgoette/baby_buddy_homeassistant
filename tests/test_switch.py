"""Test babybuddy sensors."""

import asyncio
from datetime import timedelta

import pytest

from custom_components.babybuddy.const import (
    ATTR_ACTION_ADD_FEEDING,
    ATTR_ACTION_ADD_PUMPING,
    ATTR_ACTION_ADD_SLEEP,
    ATTR_ACTION_ADD_TUMMY_TIME,
    ATTR_ACTION_DELETE_LAST_ENTRY,
    ATTR_AMOUNT,
    ATTR_CHILD,
    ATTR_DURATION,
    ATTR_END,
    ATTR_ICON_BABY,
    ATTR_ICON_BABY_BOTTLE,
    ATTR_ICON_MOTHER_NURSE,
    ATTR_ICON_SLEEP,
    ATTR_ICON_TIMER_SAND,
    ATTR_MILESTONE,
    ATTR_NOTES,
    ATTR_START,
    ATTR_TAGS,
    DOMAIN,
)
from homeassistant.components.sensor import SensorDeviceClass, SensorStateClass
from homeassistant.components.sensor.const import ATTR_STATE_CLASS
from homeassistant.components.switch import DOMAIN as SWITCH_DOMAIN
from homeassistant.const import (
    ATTR_DEVICE_CLASS,
    ATTR_DEVICE_ID,
    ATTR_ENTITY_ID,
    ATTR_ICON,
    ATTR_ID,
    ATTR_UNIT_OF_MEASUREMENT,
    SERVICE_TURN_OFF,
    SERVICE_TURN_ON,
    STATE_OFF,
    STATE_ON,
    STATE_UNKNOWN,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util

from .const import (
    ATTR_INT_10,
    MOCK_BABY_NAME,
    MOCK_BABY_SENSOR_ID,
    MOCK_BABY_SWITCH_ID,
    MOCK_DURATION,
    MOCK_SERVICE_ADD_FEEDING_NO_AMOUNT,
    MOCK_SERVICE_ADD_FEEDING_START_STOP,
    MOCK_SERVICE_ADD_FEEDING_TIMER,
    MOCK_SERVICE_ADD_PUMPING_START_STOP,
    MOCK_SERVICE_ADD_PUMPING_TIMER,
    MOCK_SERVICE_ADD_SLEEP_START_STOP,
    MOCK_SERVICE_ADD_SLEEP_TIMER,
    MOCK_SERVICE_ADD_TUMMY_TIME_START_STOP,
    MOCK_SERVICE_ADD_TUMMY_TIME_TIMER,
)


@pytest.fixture
async def test_timer(hass: HomeAssistant):
    """A fixture that returns a simple value."""
    baby_entity_id = MOCK_BABY_SWITCH_ID
    await hass.services.async_call(
        SWITCH_DOMAIN,
        SERVICE_TURN_ON,
        target={ATTR_ENTITY_ID: baby_entity_id},
        blocking=True,
    )
    switch_state = hass.states.get(baby_entity_id)

    assert switch_state
    assert switch_state.attributes[ATTR_ICON] == ATTR_ICON_TIMER_SAND
    assert switch_state.state == STATE_ON

    await asyncio.sleep(ATTR_INT_10)

    yield

    # make sure switch was cleaned up
    await asyncio.sleep(ATTR_INT_10)  # wait for "debounced_refresh"
    switch_state = hass.states.get(baby_entity_id)

    assert switch_state
    assert switch_state.attributes[ATTR_ICON] == ATTR_ICON_TIMER_SAND
    assert switch_state.state == STATE_OFF


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_service_add_feeding_start_stop(
    hass: HomeAssistant,
) -> None:
    """Test the "add feeding" service call via start/stop."""

    entity_id = f"sensor.{MOCK_BABY_NAME}_last_feeding"
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_FEEDING,
        {ATTR_CHILD: MOCK_BABY_SWITCH_ID, **MOCK_SERVICE_ADD_FEEDING_START_STOP},
        blocking=True,
    )
    state = hass.states.get(entity_id)

    assert state
    assert state.attributes[ATTR_ICON] == ATTR_ICON_BABY_BOTTLE
    assert (
        state.attributes[ATTR_NOTES] == MOCK_SERVICE_ADD_FEEDING_START_STOP[ATTR_NOTES]
    )
    assert state.attributes[ATTR_STATE_CLASS] == SensorStateClass.MEASUREMENT
    assert state.attributes[ATTR_TAGS] == MOCK_SERVICE_ADD_FEEDING_START_STOP[ATTR_TAGS]
    assert state.state == str(MOCK_SERVICE_ADD_FEEDING_START_STOP[ATTR_AMOUNT])


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_service_add_feeding_entity_id_sensor_target(
    hass: HomeAssistant,
) -> None:
    """Test targeting a switch-domain service via the child sensor entity_id.

    `_resolve_child_id` only cares about the child id embedded in the
    target's unique_id, not the entity's domain, so a legacy automation
    that grabbed the child sensor's entity_id (rather than the timer
    switch this service's own selector points at) must resolve too.
    """

    entity_id = f"sensor.{MOCK_BABY_NAME}_last_feeding"
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_FEEDING,
        MOCK_SERVICE_ADD_FEEDING_START_STOP,
        target={ATTR_ENTITY_ID: MOCK_BABY_SENSOR_ID},
        blocking=True,
    )
    state = hass.states.get(entity_id)

    assert state
    assert state.state == str(MOCK_SERVICE_ADD_FEEDING_START_STOP[ATTR_AMOUNT])


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_service_add_feeding_device_id_target(
    hass: HomeAssistant,
) -> None:
    """Test targeting a service with device_id, as pre-2.9.0 automations do.

    Reproduces https://github.com/jcgoette/baby_buddy_homeassistant/issues/179:
    an automation built before the `child` field existed targets the child's
    device directly (`target: {device_id: ...}`), which HA merges into the
    call data verbatim rather than resolving it to an entity_id.
    """

    entity_id = f"sensor.{MOCK_BABY_NAME}_last_feeding"
    child_entry = er.async_get(hass).async_get(MOCK_BABY_SWITCH_ID)
    assert child_entry and child_entry.device_id
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_FEEDING,
        MOCK_SERVICE_ADD_FEEDING_START_STOP,
        target={ATTR_DEVICE_ID: child_entry.device_id},
        blocking=True,
    )
    state = hass.states.get(entity_id)

    assert state
    assert state.state == str(MOCK_SERVICE_ADD_FEEDING_START_STOP[ATTR_AMOUNT])


@pytest.mark.usefixtures("setup_baby_buddy_entry_live", "test_timer")
async def test_service_add_feeding_timer(
    hass: HomeAssistant,
) -> None:
    """Test the "add feeding" service call via timer."""

    entity_id = f"sensor.{MOCK_BABY_NAME}_last_feeding"
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_FEEDING,
        {ATTR_CHILD: MOCK_BABY_SWITCH_ID, **MOCK_SERVICE_ADD_FEEDING_TIMER},
        blocking=True,
    )
    state = hass.states.get(entity_id)

    assert state
    assert dt_util.parse_duration(state.attributes[ATTR_DURATION]) >= timedelta(
        seconds=ATTR_INT_10
    )
    assert state.attributes[ATTR_ICON] == ATTR_ICON_BABY_BOTTLE
    assert state.attributes[ATTR_NOTES] == MOCK_SERVICE_ADD_FEEDING_TIMER[ATTR_NOTES]
    assert state.attributes[ATTR_STATE_CLASS] == SensorStateClass.MEASUREMENT
    assert state.attributes[ATTR_TAGS] == MOCK_SERVICE_ADD_FEEDING_TIMER[ATTR_TAGS]
    assert state.state == str(MOCK_SERVICE_ADD_FEEDING_TIMER[ATTR_AMOUNT])


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_service_add_pumping_start_stop(
    hass: HomeAssistant,
) -> None:
    """Test the "add pumping" service call via start/stop."""

    entity_id = f"sensor.{MOCK_BABY_NAME}_last_pumping"
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_PUMPING,
        {ATTR_CHILD: MOCK_BABY_SWITCH_ID, **MOCK_SERVICE_ADD_PUMPING_START_STOP},
        blocking=True,
    )
    state = hass.states.get(entity_id)

    assert state
    assert state.attributes[ATTR_ICON] == ATTR_ICON_MOTHER_NURSE
    assert (
        state.attributes[ATTR_NOTES] == MOCK_SERVICE_ADD_PUMPING_START_STOP[ATTR_NOTES]
    )
    assert state.attributes[ATTR_STATE_CLASS] == SensorStateClass.MEASUREMENT
    assert state.attributes[ATTR_TAGS] == MOCK_SERVICE_ADD_PUMPING_START_STOP[ATTR_TAGS]
    assert state.state == str(MOCK_SERVICE_ADD_PUMPING_START_STOP[ATTR_AMOUNT])


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_service_add_pumping_entity_id_target(
    hass: HomeAssistant,
) -> None:
    """Test targeting a service with entity_id, as pre-2.9.0 automations do."""

    entity_id = f"sensor.{MOCK_BABY_NAME}_last_pumping"
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_PUMPING,
        MOCK_SERVICE_ADD_PUMPING_START_STOP,
        target={ATTR_ENTITY_ID: MOCK_BABY_SWITCH_ID},
        blocking=True,
    )
    state = hass.states.get(entity_id)

    assert state
    assert state.state == str(MOCK_SERVICE_ADD_PUMPING_START_STOP[ATTR_AMOUNT])


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_service_add_pumping_device_id_target(
    hass: HomeAssistant,
) -> None:
    """Test targeting a service with device_id, as pre-2.9.0 automations do."""

    entity_id = f"sensor.{MOCK_BABY_NAME}_last_pumping"
    child_entry = er.async_get(hass).async_get(MOCK_BABY_SWITCH_ID)
    assert child_entry and child_entry.device_id
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_PUMPING,
        MOCK_SERVICE_ADD_PUMPING_START_STOP,
        target={ATTR_DEVICE_ID: child_entry.device_id},
        blocking=True,
    )
    state = hass.states.get(entity_id)

    assert state
    assert state.state == str(MOCK_SERVICE_ADD_PUMPING_START_STOP[ATTR_AMOUNT])


@pytest.mark.usefixtures("setup_baby_buddy_entry_live", "test_timer")
async def test_service_add_pumping_timer(
    hass: HomeAssistant,
) -> None:
    """Test the "add pumping" service call via timer."""

    entity_id = f"sensor.{MOCK_BABY_NAME}_last_pumping"
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_PUMPING,
        {ATTR_CHILD: MOCK_BABY_SWITCH_ID, **MOCK_SERVICE_ADD_PUMPING_TIMER},
        blocking=True,
    )
    state = hass.states.get(entity_id)

    assert state
    assert dt_util.parse_duration(state.attributes[ATTR_DURATION]) >= timedelta(
        seconds=ATTR_INT_10
    )
    assert state.attributes[ATTR_ICON] == ATTR_ICON_MOTHER_NURSE
    assert state.attributes[ATTR_NOTES] == MOCK_SERVICE_ADD_PUMPING_TIMER[ATTR_NOTES]
    assert state.attributes[ATTR_STATE_CLASS] == SensorStateClass.MEASUREMENT
    assert state.attributes[ATTR_TAGS] == MOCK_SERVICE_ADD_PUMPING_TIMER[ATTR_TAGS]
    assert state.state == str(MOCK_SERVICE_ADD_PUMPING_TIMER[ATTR_AMOUNT])


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_service_add_sleep_start_stop(
    hass: HomeAssistant,
) -> None:
    """Test the "add sleep" service call via start/stop."""

    entity_id = f"sensor.{MOCK_BABY_NAME}_last_sleep"
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_SLEEP,
        {ATTR_CHILD: MOCK_BABY_SWITCH_ID, **MOCK_SERVICE_ADD_SLEEP_START_STOP},
        blocking=True,
    )
    state = hass.states.get(entity_id)

    assert state
    assert state.attributes[ATTR_ICON] == ATTR_ICON_SLEEP
    assert state.attributes[ATTR_NOTES] == MOCK_SERVICE_ADD_SLEEP_START_STOP[ATTR_NOTES]
    assert state.attributes[ATTR_STATE_CLASS] == SensorStateClass.MEASUREMENT
    assert state.attributes[ATTR_TAGS] == MOCK_SERVICE_ADD_SLEEP_START_STOP[ATTR_TAGS]
    assert state.state == str(int(MOCK_DURATION.total_seconds() / 60))


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_service_add_sleep_entity_id_target(
    hass: HomeAssistant,
) -> None:
    """Test targeting a service with entity_id, as pre-2.9.0 automations do."""

    entity_id = f"sensor.{MOCK_BABY_NAME}_last_sleep"
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_SLEEP,
        MOCK_SERVICE_ADD_SLEEP_START_STOP,
        target={ATTR_ENTITY_ID: MOCK_BABY_SWITCH_ID},
        blocking=True,
    )
    state = hass.states.get(entity_id)

    assert state
    assert state.state == str(int(MOCK_DURATION.total_seconds() / 60))


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_service_add_sleep_device_id_target(
    hass: HomeAssistant,
) -> None:
    """Test targeting a service with device_id, as pre-2.9.0 automations do."""

    entity_id = f"sensor.{MOCK_BABY_NAME}_last_sleep"
    child_entry = er.async_get(hass).async_get(MOCK_BABY_SWITCH_ID)
    assert child_entry and child_entry.device_id
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_SLEEP,
        MOCK_SERVICE_ADD_SLEEP_START_STOP,
        target={ATTR_DEVICE_ID: child_entry.device_id},
        blocking=True,
    )
    state = hass.states.get(entity_id)

    assert state
    assert state.state == str(int(MOCK_DURATION.total_seconds() / 60))


@pytest.mark.usefixtures("setup_baby_buddy_entry_live", "test_timer")
async def test_service_add_sleep_timer(
    hass: HomeAssistant,
) -> None:
    """Test the "add sleep" service call via timer."""

    entity_id = f"sensor.{MOCK_BABY_NAME}_last_sleep"
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_SLEEP,
        {ATTR_CHILD: MOCK_BABY_SWITCH_ID, **MOCK_SERVICE_ADD_SLEEP_TIMER},
        blocking=True,
    )
    state = hass.states.get(entity_id)

    assert state
    assert dt_util.parse_duration(state.attributes[ATTR_DURATION]) >= timedelta(
        seconds=ATTR_INT_10
    )
    assert state.attributes[ATTR_ICON] == ATTR_ICON_SLEEP
    assert state.attributes[ATTR_NOTES] == MOCK_SERVICE_ADD_SLEEP_TIMER[ATTR_NOTES]
    assert state.attributes[ATTR_STATE_CLASS] == SensorStateClass.MEASUREMENT
    assert state.attributes[ATTR_TAGS] == MOCK_SERVICE_ADD_SLEEP_TIMER[ATTR_TAGS]
    assert state.state == "0"  # int() on ~10 sec == 0


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_service_add_tummy_time_start_stop(
    hass: HomeAssistant,
) -> None:
    """Test the "add tummy time" service call via start/stop."""

    entity_id = f"sensor.{MOCK_BABY_NAME}_last_tummy_time"
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_TUMMY_TIME,
        {ATTR_CHILD: MOCK_BABY_SWITCH_ID, **MOCK_SERVICE_ADD_TUMMY_TIME_START_STOP},
        blocking=True,
    )
    state = hass.states.get(entity_id)

    assert state
    assert state.attributes[ATTR_ICON] == ATTR_ICON_BABY
    assert (
        state.attributes[ATTR_MILESTONE]
        == MOCK_SERVICE_ADD_TUMMY_TIME_START_STOP[ATTR_MILESTONE]
    )
    assert (
        state.attributes[ATTR_NOTES]
        == MOCK_SERVICE_ADD_TUMMY_TIME_START_STOP[ATTR_NOTES]
    )
    assert state.attributes[ATTR_STATE_CLASS] == SensorStateClass.MEASUREMENT
    assert (
        state.attributes[ATTR_TAGS] == MOCK_SERVICE_ADD_TUMMY_TIME_START_STOP[ATTR_TAGS]
    )
    assert state.state == str(int(MOCK_DURATION.total_seconds() / 60))


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_service_add_tummy_time_entity_id_target(
    hass: HomeAssistant,
) -> None:
    """Test targeting a service with entity_id, as pre-2.9.0 automations do."""

    entity_id = f"sensor.{MOCK_BABY_NAME}_last_tummy_time"
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_TUMMY_TIME,
        MOCK_SERVICE_ADD_TUMMY_TIME_START_STOP,
        target={ATTR_ENTITY_ID: MOCK_BABY_SWITCH_ID},
        blocking=True,
    )
    state = hass.states.get(entity_id)

    assert state
    assert state.state == str(int(MOCK_DURATION.total_seconds() / 60))


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_service_add_tummy_time_device_id_target(
    hass: HomeAssistant,
) -> None:
    """Test targeting a service with device_id, as pre-2.9.0 automations do."""

    entity_id = f"sensor.{MOCK_BABY_NAME}_last_tummy_time"
    child_entry = er.async_get(hass).async_get(MOCK_BABY_SWITCH_ID)
    assert child_entry and child_entry.device_id
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_TUMMY_TIME,
        MOCK_SERVICE_ADD_TUMMY_TIME_START_STOP,
        target={ATTR_DEVICE_ID: child_entry.device_id},
        blocking=True,
    )
    state = hass.states.get(entity_id)

    assert state
    assert state.state == str(int(MOCK_DURATION.total_seconds() / 60))


@pytest.mark.usefixtures("setup_baby_buddy_entry_live", "test_timer")
async def test_service_add_tummy_time_timer(
    hass: HomeAssistant,
) -> None:
    """Test the "add tummy time" service call via timer."""

    entity_id = f"sensor.{MOCK_BABY_NAME}_last_tummy_time"
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_TUMMY_TIME,
        {ATTR_CHILD: MOCK_BABY_SWITCH_ID, **MOCK_SERVICE_ADD_TUMMY_TIME_TIMER},
        blocking=True,
    )
    state = hass.states.get(entity_id)

    assert state
    assert dt_util.parse_duration(state.attributes[ATTR_DURATION]) >= timedelta(
        seconds=ATTR_INT_10
    )
    assert state.attributes[ATTR_ICON] == ATTR_ICON_BABY
    assert (
        state.attributes[ATTR_MILESTONE]
        == MOCK_SERVICE_ADD_TUMMY_TIME_TIMER[ATTR_MILESTONE]
    )
    assert state.attributes[ATTR_STATE_CLASS] == SensorStateClass.MEASUREMENT
    assert state.attributes[ATTR_TAGS] == MOCK_SERVICE_ADD_TUMMY_TIME_TIMER[ATTR_TAGS]
    assert state.state == "0"  # int() on ~10 sec == 0


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_service_start_timer(
    hass: HomeAssistant,
) -> None:
    """Test the "start timer" service call."""

    await hass.services.async_call(
        DOMAIN,
        "start_timer",
        {ATTR_CHILD: MOCK_BABY_SWITCH_ID},
        blocking=True,
    )
    switch_state = hass.states.get(MOCK_BABY_SWITCH_ID)

    assert switch_state
    assert switch_state.state == STATE_ON

    await hass.services.async_call(
        SWITCH_DOMAIN,
        SERVICE_TURN_OFF,
        target={ATTR_ENTITY_ID: MOCK_BABY_SWITCH_ID},
        blocking=True,
    )


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_service_start_timer_entity_id_target(
    hass: HomeAssistant,
) -> None:
    """Test targeting a service with entity_id, as pre-2.9.0 automations do."""

    await hass.services.async_call(
        DOMAIN,
        "start_timer",
        {},
        target={ATTR_ENTITY_ID: MOCK_BABY_SWITCH_ID},
        blocking=True,
    )
    switch_state = hass.states.get(MOCK_BABY_SWITCH_ID)

    assert switch_state
    assert switch_state.state == STATE_ON

    await hass.services.async_call(
        SWITCH_DOMAIN,
        SERVICE_TURN_OFF,
        target={ATTR_ENTITY_ID: MOCK_BABY_SWITCH_ID},
        blocking=True,
    )


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_service_start_timer_device_id_target(
    hass: HomeAssistant,
) -> None:
    """Test targeting a service with device_id, as pre-2.9.0 automations do."""

    child_entry = er.async_get(hass).async_get(MOCK_BABY_SWITCH_ID)
    assert child_entry and child_entry.device_id
    await hass.services.async_call(
        DOMAIN,
        "start_timer",
        {},
        target={ATTR_DEVICE_ID: child_entry.device_id},
        blocking=True,
    )
    switch_state = hass.states.get(MOCK_BABY_SWITCH_ID)

    assert switch_state
    assert switch_state.state == STATE_ON

    await hass.services.async_call(
        SWITCH_DOMAIN,
        SERVICE_TURN_OFF,
        target={ATTR_ENTITY_ID: MOCK_BABY_SWITCH_ID},
        blocking=True,
    )


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_last_feeding_time_without_amount(
    hass: HomeAssistant,
) -> None:
    """Test the last feeding time sensor for a feeding without amount (#187)."""

    # The live server rejects overlapping feedings and sorts by start time, so
    # place this entry right after the latest feeding the earlier tests added.
    previous = hass.states.get(f"sensor.{MOCK_BABY_NAME}_last_feeding")
    start = (
        dt_util.parse_datetime(previous.attributes[ATTR_END]) + timedelta(seconds=1)
        if previous and previous.attributes.get(ATTR_END)
        else dt_util.now() - timedelta(minutes=1)
    )
    end = dt_util.now()
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_FEEDING,
        {
            ATTR_CHILD: MOCK_BABY_SWITCH_ID,
            **MOCK_SERVICE_ADD_FEEDING_NO_AMOUNT,
            ATTR_START: start,
            ATTR_END: end,
        },
        blocking=True,
    )

    time_state = hass.states.get(f"sensor.{MOCK_BABY_NAME}_last_feeding_time")
    assert time_state
    assert time_state.attributes[ATTR_DEVICE_CLASS] == SensorDeviceClass.TIMESTAMP
    assert time_state.attributes[ATTR_ICON] == ATTR_ICON_BABY_BOTTLE
    assert ATTR_STATE_CLASS not in time_state.attributes
    assert ATTR_UNIT_OF_MEASUREMENT not in time_state.attributes
    assert time_state.attributes[ATTR_AMOUNT] is None
    assert dt_util.parse_datetime(time_state.state) == end.replace(microsecond=0)

    # The amount sensor is unchanged: no amount logged, so no state.
    amount_state = hass.states.get(f"sensor.{MOCK_BABY_NAME}_last_feeding")
    assert amount_state
    assert amount_state.state == STATE_UNKNOWN
    assert amount_state.attributes[ATTR_ID] == time_state.attributes[ATTR_ID]


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_last_pumping_time(
    hass: HomeAssistant,
) -> None:
    """Test the last pumping time sensor."""

    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_PUMPING,
        {ATTR_CHILD: MOCK_BABY_SWITCH_ID, **MOCK_SERVICE_ADD_PUMPING_START_STOP},
        blocking=True,
    )

    time_state = hass.states.get(f"sensor.{MOCK_BABY_NAME}_last_pumping_time")
    assert time_state
    assert time_state.attributes[ATTR_DEVICE_CLASS] == SensorDeviceClass.TIMESTAMP
    assert time_state.attributes[ATTR_ICON] == ATTR_ICON_MOTHER_NURSE
    # The live server may move the entry to now() if its time range overlaps
    # an earlier test entry, so compare against the entry actually stored.
    # Timestamp states are rounded to whole seconds.
    assert dt_util.parse_datetime(time_state.state) == dt_util.parse_datetime(
        time_state.attributes[ATTR_END]
    ).replace(microsecond=0)
    amount_state = hass.states.get(f"sensor.{MOCK_BABY_NAME}_last_pumping")
    assert amount_state
    assert amount_state.state == str(MOCK_SERVICE_ADD_PUMPING_START_STOP[ATTR_AMOUNT])


@pytest.mark.usefixtures("setup_baby_buddy_entry_live")
async def test_delete_last_entry_via_feeding_time_sensor(
    hass: HomeAssistant,
) -> None:
    """Test delete_last_entry resolves the time sensor to the feedings endpoint."""

    entity_id = f"sensor.{MOCK_BABY_NAME}_last_feeding_time"
    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_ADD_FEEDING,
        {ATTR_CHILD: MOCK_BABY_SWITCH_ID, **MOCK_SERVICE_ADD_FEEDING_NO_AMOUNT},
        blocking=True,
    )
    added_id = hass.states.get(entity_id).attributes[ATTR_ID]

    await hass.services.async_call(
        DOMAIN,
        ATTR_ACTION_DELETE_LAST_ENTRY,
        {ATTR_ENTITY_ID: entity_id},
        blocking=True,
    )
    await asyncio.sleep(ATTR_INT_10)  # wait for "debounced_refresh"
    await hass.async_block_till_done()

    state = hass.states.get(entity_id)
    assert state
    assert state.attributes.get(ATTR_ID) != added_id
