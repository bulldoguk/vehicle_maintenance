"""Set up Vehicle Maintenance."""

from __future__ import annotations

from datetime import date

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import entity_registry as er
from homeassistant.util import slugify
from homeassistant.util import dt as dt_util
import voluptuous as vol

from .const import (
    DOMAIN,
    ODOMETER_SOURCES,
    PLATFORMS,
    SERVICE_ADD_TASK,
    SERVICE_ADD_VEHICLE,
    SERVICE_MARK_TASK_COMPLETED,
    SERVICE_SET_ODOMETER,
    SOURCE_ENTITY,
    SOURCE_MANUAL,
)
from .coordinator import VehicleMaintenanceManager
from .storage import TaskRecord, VehicleRecord

ADD_VEHICLE_SCHEMA = vol.Schema(
    {
        vol.Required("vehicle_id"): str,
        vol.Required("name"): str,
        vol.Required("odometer_source_type"): vol.In(ODOMETER_SOURCES),
        vol.Optional("odometer_entity"): str,
        vol.Optional("manual_odometer"): vol.Coerce(float),
        vol.Optional("due_soon_miles", default=250): vol.All(
            vol.Coerce(int), vol.Range(min=0)
        ),
        vol.Optional("notes", default=""): str,
    }
)

ADD_TASK_SCHEMA = vol.Schema(
    {
        vol.Required("vehicle_id"): str,
        vol.Required("title"): str,
        vol.Optional("task_id"): str,
        vol.Optional("interval_miles"): vol.All(vol.Coerce(int), vol.Range(min=1)),
        vol.Optional("interval_months"): vol.All(vol.Coerce(int), vol.Range(min=1)),
        vol.Optional("last_service_mileage"): vol.Coerce(float),
        vol.Optional("last_service_date"): str,
        vol.Optional("icon"): str,
        vol.Optional("notes", default=""): str,
    }
)

SET_ODOMETER_SCHEMA = vol.Schema(
    {
        vol.Required("vehicle_id"): str,
        vol.Required("odometer"): vol.Coerce(float),
    }
)

MARK_TASK_COMPLETED_SCHEMA = vol.Schema(
    {
        vol.Optional("task_id"): str,
        vol.Optional("entity_id"): str,
        vol.Optional("completed_mileage"): vol.Coerce(float),
        vol.Optional("completed_date"): str,
    }
)


async def async_setup(hass: HomeAssistant, config: dict) -> bool:  # noqa: ARG001
    """Set up the integration from YAML."""
    return True


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Vehicle Maintenance from a config entry."""
    manager = VehicleMaintenanceManager(hass)
    await manager.async_initialize()

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = manager

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    await _async_register_services(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if not unload_ok:
        return False

    manager: VehicleMaintenanceManager = hass.data[DOMAIN].pop(entry.entry_id)
    await manager.async_unload()
    if not hass.data[DOMAIN]:
        hass.data.pop(DOMAIN)
    return True


async def _async_register_services(hass: HomeAssistant) -> None:
    if hass.services.has_service(DOMAIN, SERVICE_ADD_VEHICLE):
        return

    def _get_manager() -> VehicleMaintenanceManager:
        entries = hass.data.get(DOMAIN, {})
        if not entries:
            raise ValueError("Vehicle Maintenance is not configured")
        return next(iter(entries.values()))

    async def async_add_vehicle(call: ServiceCall) -> None:
        manager = _get_manager()
        data = dict(call.data)
        source_type = data["odometer_source_type"]
        if source_type == SOURCE_ENTITY and not data.get("odometer_entity"):
            raise ValueError("odometer_entity is required for entity-backed vehicles")
        if source_type == SOURCE_MANUAL and data.get("manual_odometer") is None:
            raise ValueError("manual_odometer is required for manual vehicles")

        vehicle_id = slugify(data["vehicle_id"])
        if manager.get_vehicle(vehicle_id) is not None:
            raise ValueError(f"Vehicle already exists: {vehicle_id}")
        vehicle = VehicleRecord(
            vehicle_id=vehicle_id,
            name=data["name"],
            odometer_source_type=source_type,
            odometer_entity=data.get("odometer_entity"),
            manual_odometer=data.get("manual_odometer"),
            due_soon_miles=data["due_soon_miles"],
            notes=data.get("notes", ""),
        )
        await manager.async_add_vehicle(vehicle)

    async def async_add_task(call: ServiceCall) -> None:
        manager = _get_manager()
        data = dict(call.data)
        vehicle_id = slugify(data["vehicle_id"])
        vehicle = manager.get_vehicle(vehicle_id)
        if vehicle is None:
            raise ValueError(f"Unknown vehicle_id: {vehicle_id}")
        if data.get("interval_miles") is None and data.get("interval_months") is None:
            raise ValueError("interval_miles or interval_months is required")

        task_id = slugify(data.get("task_id") or f"{vehicle_id}_{data['title']}")
        if manager.get_task(task_id) is not None:
            raise ValueError(f"Task already exists: {task_id}")
        current_mileage = manager.get_current_mileage(vehicle_id)
        last_service_mileage = data.get("last_service_mileage")
        if last_service_mileage is None and data.get("interval_miles") is not None:
            last_service_mileage = current_mileage
        if data.get("interval_miles") is not None and last_service_mileage is None:
            raise ValueError("last_service_mileage is required when current mileage is unavailable")

        last_service_date = data.get("last_service_date") or date.today().isoformat()
        task = TaskRecord(
            task_id=task_id,
            vehicle_id=vehicle_id,
            title=data["title"],
            interval_miles=data.get("interval_miles"),
            interval_months=data.get("interval_months"),
            last_service_mileage=last_service_mileage,
            last_service_date=last_service_date,
            icon=data.get("icon"),
            notes=data.get("notes", ""),
        )
        await manager.async_add_task(task)

    async def async_set_odometer(call: ServiceCall) -> None:
        manager = _get_manager()
        await manager.async_set_manual_odometer(
            slugify(call.data["vehicle_id"]), call.data["odometer"]
        )

    async def async_mark_task_completed(call: ServiceCall) -> None:
        manager = _get_manager()
        task_id = call.data.get("task_id")
        entity_id = call.data.get("entity_id")
        if not task_id and not entity_id:
            raise ValueError("task_id or entity_id is required")
        if not task_id and entity_id:
            entity_registry = er.async_get(hass)
            entry = entity_registry.async_get(entity_id)
            if entry is None or not entry.unique_id.startswith("vehicle_maintenance_"):
                raise ValueError(f"Unknown entity_id: {entity_id}")
            task_id = entry.unique_id.replace("vehicle_maintenance_", "", 1)

        completed_date = None
        if call.data.get("completed_date"):
            parsed_date = dt_util.parse_date(call.data["completed_date"])
            if parsed_date is None:
                raise ValueError(f"Invalid completed_date: {call.data['completed_date']}")
            completed_date = parsed_date

        await manager.async_mark_task_completed(
            task_id=task_id,
            completed_mileage=call.data.get("completed_mileage"),
            completed_date=completed_date,
        )

    hass.services.async_register(
        DOMAIN, SERVICE_ADD_VEHICLE, async_add_vehicle, schema=ADD_VEHICLE_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_ADD_TASK, async_add_task, schema=ADD_TASK_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_SET_ODOMETER, async_set_odometer, schema=SET_ODOMETER_SCHEMA
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_MARK_TASK_COMPLETED,
        async_mark_task_completed,
        schema=MARK_TASK_COMPLETED_SCHEMA,
    )
