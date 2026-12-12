"""Set up Vehicle Maintenance."""

from __future__ import annotations

from datetime import date

import voluptuous as vol
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant, ServiceCall
from homeassistant.helpers import entity_registry as er
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify

from .const import (
    DOMAIN,
    ODOMETER_SOURCES,
    PLATFORMS,
    SERVICE_ADD_GAS_PURCHASE,
    SERVICE_ADD_TASK,
    SERVICE_ADD_VEHICLE,
    SERVICE_DELETE_GAS_PURCHASE,
    SERVICE_DELETE_TASK,
    SERVICE_DELETE_VEHICLE,
    SERVICE_MARK_TASK_COMPLETED,
    SERVICE_SET_ODOMETER,
    SERVICE_UPDATE_GAS_PURCHASE,
    SERVICE_UPDATE_SERVICE_HISTORY,
    SERVICE_UPDATE_TASK,
    SOURCE_ENTITY,
    SOURCE_MANUAL,
    TASK_CATEGORIES,
)
from .coordinator import VehicleMaintenanceManager
from .panel import async_register_panel, async_unregister_panel
from .storage import TaskRecord, VehicleRecord
from .websocket import async_register_websockets

ADD_VEHICLE_SCHEMA = vol.Schema(
    {
        vol.Required("vehicle_id"): str,
        vol.Required("name"): str,
        vol.Required("odometer_source_type"): vol.In(ODOMETER_SOURCES),
        vol.Optional("odometer_entity"): str,
        vol.Optional("manual_odometer"): vol.Coerce(float),
        vol.Optional("due_soon_miles", default=250): vol.All(vol.Coerce(int), vol.Range(min=0)),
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
        vol.Optional("due_soon_miles"): vol.All(vol.Coerce(int), vol.Range(min=0)),
        vol.Optional("last_service_mileage"): vol.Coerce(float),
        vol.Optional("last_service_date"): str,
        vol.Optional("category"): vol.In(TASK_CATEGORIES),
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
        vol.Optional("cost"): vol.Coerce(float),
        vol.Optional("notes"): str,
    }
)

UPDATE_SERVICE_HISTORY_SCHEMA = vol.Schema(
    {
        vol.Required("service_id"): str,
        vol.Optional("task_title"): str,
        vol.Optional("completed_mileage"): vol.Any(vol.Coerce(float), None),
        vol.Optional("completed_date"): str,
        vol.Optional("cost"): vol.Any(vol.Coerce(float), None),
        vol.Optional("notes"): str,
    }
)

DELETE_TASK_SCHEMA = vol.Schema(
    {
        vol.Optional("task_id"): str,
        vol.Optional("entity_id"): str,
    }
)

DELETE_VEHICLE_SCHEMA = vol.Schema(
    {
        vol.Required("vehicle_id"): str,
    }
)

ADD_GAS_PURCHASE_SCHEMA = vol.Schema(
    {
        vol.Required("vehicle_id"): str,
        vol.Optional("purchase_date"): str,
        vol.Optional("gallons"): vol.Coerce(float),
        vol.Optional("total_cost"): vol.Coerce(float),
        vol.Optional("price_per_gallon"): vol.Coerce(float),
        vol.Optional("notes", default=""): str,
    }
)

UPDATE_GAS_PURCHASE_SCHEMA = vol.Schema(
    {
        vol.Required("purchase_id"): str,
        vol.Optional("purchase_date"): str,
        vol.Optional("gallons"): vol.Any(vol.Coerce(float), None),
        vol.Optional("total_cost"): vol.Any(vol.Coerce(float), None),
        vol.Optional("price_per_gallon"): vol.Any(vol.Coerce(float), None),
        vol.Optional("mileage"): vol.Any(vol.Coerce(float), None),
        vol.Optional("notes"): str,
    }
)

DELETE_GAS_PURCHASE_SCHEMA = vol.Schema(
    {
        vol.Required("purchase_id"): str,
    }
)

UPDATE_TASK_SCHEMA = vol.Schema(
    {
        vol.Optional("task_id"): str,
        vol.Optional("entity_id"): str,
        vol.Optional("title"): str,
        vol.Optional("interval_miles"): vol.All(vol.Coerce(int), vol.Range(min=1)),
        vol.Optional("interval_months"): vol.All(vol.Coerce(int), vol.Range(min=1)),
        vol.Optional("due_soon_miles"): vol.Any(vol.All(vol.Coerce(int), vol.Range(min=0)), None),
        vol.Optional("last_service_mileage"): vol.Coerce(float),
        vol.Optional("last_service_date"): str,
        vol.Optional("category"): vol.Any(vol.In(TASK_CATEGORIES), None),
        vol.Optional("icon"): vol.Any(str, None),
        vol.Optional("notes"): str,
        vol.Optional("next_due_mileage_override"): vol.Any(vol.Coerce(float), None),
        vol.Optional("next_due_date_override"): vol.Any(str, None),
        vol.Optional("clear_interval_miles", default=False): bool,
        vol.Optional("clear_interval_months", default=False): bool,
        vol.Optional("clear_next_due_mileage_override", default=False): bool,
        vol.Optional("clear_next_due_date_override", default=False): bool,
    }
)


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Set up Vehicle Maintenance from a config entry."""
    manager = VehicleMaintenanceManager(hass)
    await manager.async_initialize()
    entry.runtime_data = manager
    hass.data.setdefault(DOMAIN, {})[entry.entry_id] = manager

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    _async_register_services(hass, entry)
    await async_register_panel(hass, entry)
    await async_register_websockets(hass)
    return True


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    """Unload a config entry."""
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if not unload_ok:
        return False

    await entry.runtime_data.async_unload()
    hass.data.get(DOMAIN, {}).pop(entry.entry_id, None)
    async_unregister_panel(hass)
    return True


def _async_register_services(hass: HomeAssistant, entry: ConfigEntry) -> None:
    ALL_SERVICES = (
        SERVICE_ADD_VEHICLE,
        SERVICE_ADD_TASK,
        SERVICE_DELETE_VEHICLE,
        SERVICE_UPDATE_TASK,
        SERVICE_SET_ODOMETER,
        SERVICE_MARK_TASK_COMPLETED,
        SERVICE_DELETE_TASK,
        SERVICE_UPDATE_SERVICE_HISTORY,
        SERVICE_ADD_GAS_PURCHASE,
        SERVICE_UPDATE_GAS_PURCHASE,
        SERVICE_DELETE_GAS_PURCHASE,
    )

    def _get_manager() -> VehicleMaintenanceManager:
        entries = hass.config_entries.async_entries(DOMAIN, include_disabled=False)
        if not entries:
            raise ValueError("Vehicle Maintenance is not configured")
        return entries[0].runtime_data

    def _resolve_task_id(call: ServiceCall) -> str:
        manager = _get_manager()
        task_id = call.data.get("task_id")
        entity_id = call.data.get("entity_id")
        if not task_id and not entity_id:
            raise ValueError("task_id or entity_id is required")
        if task_id:
            return task_id

        entity_registry = er.async_get(hass)
        entry = entity_registry.async_get(entity_id)
        if entry is None or not entry.unique_id.startswith("vehicle_maintenance_"):
            raise ValueError(f"Unknown entity_id: {entity_id}")
        unique_tail = entry.unique_id.replace("vehicle_maintenance_", "", 1)
        if manager.get_task(unique_tail) is not None:
            return unique_tail
        for task in manager.get_task_records():
            if unique_tail.startswith(f"{task.task_id}_"):
                return task.task_id
        raise ValueError(f"Unable to resolve task_id for entity_id: {entity_id}")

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
            due_soon_miles=data.get("due_soon_miles"),
            last_service_mileage=last_service_mileage,
            last_service_date=last_service_date,
            category=data.get("category"),
            icon=data.get("icon"),
            notes=data.get("notes", ""),
        )
        await manager.async_add_task(task)

    async def async_delete_vehicle(call: ServiceCall) -> None:
        manager = _get_manager()
        await manager.async_delete_vehicle(slugify(call.data["vehicle_id"]))

    async def async_set_odometer(call: ServiceCall) -> None:
        manager = _get_manager()
        await manager.async_set_manual_odometer(
            slugify(call.data["vehicle_id"]), call.data["odometer"]
        )

    async def async_update_task(call: ServiceCall) -> None:
        manager = _get_manager()
        task_id = _resolve_task_id(call)

        updates = {}
        for key in (
            "title",
            "interval_miles",
            "interval_months",
            "due_soon_miles",
            "last_service_mileage",
            "category",
            "icon",
            "notes",
            "next_due_mileage_override",
        ):
            if key in call.data:
                updates[key] = call.data[key]

        if call.data.get("clear_interval_miles"):
            updates["interval_miles"] = None
        if call.data.get("clear_interval_months"):
            updates["interval_months"] = None
        if call.data.get("clear_next_due_mileage_override"):
            updates["next_due_mileage_override"] = None
        if call.data.get("clear_next_due_date_override"):
            updates["next_due_date_override"] = None

        if "last_service_date" in call.data:
            parsed_date = dt_util.parse_date(call.data["last_service_date"])
            if parsed_date is None:
                raise ValueError(f"Invalid last_service_date: {call.data['last_service_date']}")
            updates["last_service_date"] = parsed_date.isoformat()
        if "next_due_date_override" in call.data:
            parsed_date = dt_util.parse_date(call.data["next_due_date_override"])
            if parsed_date is None:
                raise ValueError(
                    f"Invalid next_due_date_override: {call.data['next_due_date_override']}"
                )
            updates["next_due_date_override"] = parsed_date.isoformat()

        await manager.async_update_task(task_id, updates)

    async def async_mark_task_completed(call: ServiceCall) -> None:
        manager = _get_manager()
        task_id = _resolve_task_id(call)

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
            cost=call.data.get("cost"),
            notes=call.data.get("notes", ""),
        )

    async def async_update_service_history(call: ServiceCall) -> None:
        manager = _get_manager()
        updates = {}
        for key in ("task_title", "completed_mileage", "cost", "notes"):
            if key in call.data:
                updates[key] = call.data[key]

        if "completed_date" in call.data:
            parsed_date = dt_util.parse_date(call.data["completed_date"])
            if parsed_date is None:
                raise ValueError(f"Invalid completed_date: {call.data['completed_date']}")
            updates["completed_date"] = parsed_date.isoformat()

        await manager.async_update_service_history(call.data["service_id"], updates)

    async def async_delete_task(call: ServiceCall) -> None:
        manager = _get_manager()
        task_id = _resolve_task_id(call)
        await manager.async_delete_task(task_id)

    async def async_add_gas_purchase(call: ServiceCall) -> None:
        manager = _get_manager()
        vehicle_id = slugify(call.data["vehicle_id"])
        await manager.async_add_gas_purchase(
            vehicle_id=vehicle_id,
            purchase_date=call.data.get("purchase_date"),
            gallons=call.data.get("gallons"),
            total_cost=call.data.get("total_cost"),
            price_per_gallon=call.data.get("price_per_gallon"),
            notes=call.data.get("notes", ""),
        )

    async def async_update_gas_purchase(call: ServiceCall) -> None:
        manager = _get_manager()
        updates = {
            k: call.data[k]
            for k in (
                "purchase_date",
                "gallons",
                "total_cost",
                "price_per_gallon",
                "mileage",
                "notes",
            )
            if k in call.data
        }
        await manager.async_update_gas_purchase(call.data["purchase_id"], updates)

    async def async_delete_gas_purchase(call: ServiceCall) -> None:
        manager = _get_manager()
        await manager.async_delete_gas_purchase(call.data["purchase_id"])

    hass.services.async_register(
        DOMAIN, SERVICE_ADD_VEHICLE, async_add_vehicle, schema=ADD_VEHICLE_SCHEMA
    )
    hass.services.async_register(DOMAIN, SERVICE_ADD_TASK, async_add_task, schema=ADD_TASK_SCHEMA)
    hass.services.async_register(
        DOMAIN, SERVICE_DELETE_VEHICLE, async_delete_vehicle, schema=DELETE_VEHICLE_SCHEMA
    )
    hass.services.async_register(
        DOMAIN, SERVICE_UPDATE_TASK, async_update_task, schema=UPDATE_TASK_SCHEMA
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
    hass.services.async_register(
        DOMAIN,
        SERVICE_DELETE_TASK,
        async_delete_task,
        schema=DELETE_TASK_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_UPDATE_SERVICE_HISTORY,
        async_update_service_history,
        schema=UPDATE_SERVICE_HISTORY_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_ADD_GAS_PURCHASE,
        async_add_gas_purchase,
        schema=ADD_GAS_PURCHASE_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_UPDATE_GAS_PURCHASE,
        async_update_gas_purchase,
        schema=UPDATE_GAS_PURCHASE_SCHEMA,
    )
    hass.services.async_register(
        DOMAIN,
        SERVICE_DELETE_GAS_PURCHASE,
        async_delete_gas_purchase,
        schema=DELETE_GAS_PURCHASE_SCHEMA,
    )

    def _remove_services() -> None:
        for svc in ALL_SERVICES:
            hass.services.async_remove(DOMAIN, svc)

    entry.async_on_unload(_remove_services)
