"""Websocket commands for Vehicle Maintenance."""

from __future__ import annotations

from datetime import date
from typing import Any

import voluptuous as vol
from homeassistant.components import websocket_api
from homeassistant.components.websocket_api import connection, messages
from homeassistant.core import HomeAssistant, callback
from homeassistant.util import dt as dt_util

from .const import (
    DOMAIN,
    SOURCE_ENTITY,
    SOURCE_MANUAL,
    TASK_CATEGORIES,
    TASK_CATEGORY_LABELS,
)
from .coordinator import VehicleMaintenanceManager
from .storage import TaskRecord, VehicleRecord


def _get_manager(hass: HomeAssistant) -> VehicleMaintenanceManager:
    entries = hass.config_entries.async_entries(DOMAIN, include_disabled=False)
    if not entries:
        raise ValueError("Vehicle Maintenance is not configured")
    return entries[0].runtime_data


def _serialize_vehicle(manager: VehicleMaintenanceManager, vehicle: VehicleRecord) -> dict[str, Any]:
    odometer = manager.get_vehicle_odometer_details(vehicle.vehicle_id)
    return {
        "vehicle_id": vehicle.vehicle_id,
        "name": vehicle.name,
        "odometer_source_type": vehicle.odometer_source_type,
        "odometer_entity": vehicle.odometer_entity,
        "manual_odometer": vehicle.manual_odometer,
        "current_mileage": odometer.get("current_mileage"),
        "odometer_status": odometer.get("status"),
        "odometer_error": odometer.get("error"),
        "due_soon_miles": vehicle.due_soon_miles,
        "notes": vehicle.notes,
    }


def _serialize_task(manager: VehicleMaintenanceManager, task: TaskRecord) -> dict[str, Any]:
    task_state = manager.get_task_state(task.task_id)["attributes"]
    is_due = manager.get_task_state(task.task_id)["is_due"]
    status = "Due now" if is_due else "Due soon" if task_state.get("is_due_soon") else "Tracked"
    has_miles = task.interval_miles is not None
    has_months = task.interval_months is not None
    has_days = task.interval_days is not None
    has_time = has_months or has_days
    rule = "Mileage or Time" if has_miles and has_time else "Mileage Only" if has_miles else "Time Only"
    due_reason = task_state.get("due_reason", "none")
    next_due_trigger = task_state.get("next_due_trigger", "none")
    status_detail = ""
    if due_reason == "both":
        status_detail = "Mileage and date thresholds reached"
    elif due_reason == "mileage":
        status_detail = "Mileage threshold reached"
    elif due_reason == "date":
        status_detail = "Date threshold reached"
    elif next_due_trigger == "both":
        status_detail = "Mileage and date are tracking closely"
    elif next_due_trigger == "mileage":
        status_detail = "Mileage will trigger first"
    elif next_due_trigger == "date":
        status_detail = "Date will trigger first"
    return {
        "task_id": task.task_id,
        "vehicle_id": task.vehicle_id,
        "vehicle_name": task_state.get("vehicle_name", task.vehicle_id),
        "title": task.title,
        "category": task.category,
        "category_label": TASK_CATEGORY_LABELS.get(task.category or "", ""),
        "rule": rule,
        "status": status,
        "status_detail": status_detail,
        "current_mileage": task_state.get("current_mileage"),
        "interval_miles": task.interval_miles,
        "interval_months": task.interval_months,
        "interval_days": task.interval_days,
        "due_soon_miles": task.due_soon_miles,
        "last_service_mileage": task.last_service_mileage,
        "last_service_date": task.last_service_date,
        "next_due_mileage": task_state.get("next_due_mileage"),
        "next_due_date": task_state.get("next_due_date"),
        "days_remaining": task_state.get("days_remaining"),
        "due_reason": due_reason,
        "next_due_trigger": next_due_trigger,
        "next_due_mileage_override": task.next_due_mileage_override,
        "next_due_date_override": task.next_due_date_override,
        "miles_remaining": task_state.get("miles_remaining"),
        "notes": task.notes,
        "icon": task.icon,
        "is_due": is_due,
        "is_due_soon": task_state.get("is_due_soon", False),
        "is_due_soon_by_mileage": task_state.get("is_due_soon_by_mileage", False),
        "is_due_soon_by_date": task_state.get("is_due_soon_by_date", False),
    }


def _serialize_service_history(record: Any) -> dict[str, Any]:
    return {
        "service_id": record.service_id,
        "task_id": record.task_id,
        "vehicle_id": record.vehicle_id,
        "vehicle_name": record.vehicle_name,
        "task_title": record.task_title,
        "category": record.category,
        "category_label": TASK_CATEGORY_LABELS.get(record.category or "", ""),
        "completed_mileage": record.completed_mileage,
        "completed_date": record.completed_date,
        "cost": record.cost,
        "notes": record.notes,
        "created_at": record.created_at,
    }


def _serialize_gas_purchase(record: Any) -> dict[str, Any]:
    return {
        "purchase_id": record.purchase_id,
        "vehicle_id": record.vehicle_id,
        "vehicle_name": record.vehicle_name,
        "purchase_date": record.purchase_date,
        "mileage": record.mileage,
        "gallons": record.gallons,
        "total_cost": record.total_cost,
        "price_per_gallon": record.price_per_gallon,
        "notes": record.notes,
        "created_at": record.created_at,
    }


def _build_gas_analytics(purchases: list) -> dict[str, Any]:
    by_vehicle: dict[str, dict] = {}
    by_month: dict[str, dict] = {}
    by_year: dict[str, dict] = {}

    def _acc(bucket: dict, key: str, cost: float | None, gallons: float | None) -> None:
        if key not in bucket:
            bucket[key] = {"total_cost": 0.0, "total_gallons": 0.0, "fill_up_count": 0}
        entry = bucket[key]
        entry["fill_up_count"] += 1
        if cost is not None:
            entry["total_cost"] = round(entry["total_cost"] + cost, 2)
        if gallons is not None:
            entry["total_gallons"] = round(entry["total_gallons"] + gallons, 4)

    for p in purchases:
        _acc(by_vehicle, p.vehicle_id, p.total_cost, p.gallons)
        if p.purchase_date and len(p.purchase_date) >= 7:
            _acc(by_month, p.purchase_date[:7], p.total_cost, p.gallons)
            _acc(by_year, p.purchase_date[:4], p.total_cost, p.gallons)

    # Attach vehicle names
    for p in purchases:
        if p.vehicle_id in by_vehicle and "vehicle_name" not in by_vehicle[p.vehicle_id]:
            by_vehicle[p.vehicle_id]["vehicle_name"] = p.vehicle_name

    return {"by_vehicle": by_vehicle, "by_month": by_month, "by_year": by_year}


@callback
def websocket_get_dashboard(
    hass: HomeAssistant, conn: connection.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Return dashboard data."""
    manager = _get_manager(hass)
    purchases = manager.store.gas_purchases
    conn.send_result(
        msg["id"],
        {
            "vehicles": [
                _serialize_vehicle(manager, vehicle)
                for vehicle in manager.get_vehicle_records()
            ],
            "tasks": [
                _serialize_task(manager, task)
                for task in manager.get_task_records()
            ],
            "service_history": [
                _serialize_service_history(record)
                for record in manager.get_service_history_records()
            ],
            "gas_purchases": [_serialize_gas_purchase(r) for r in purchases],
            "gas_analytics": _build_gas_analytics(purchases),
        },
    )


@websocket_api.async_response
async def websocket_add_vehicle(
    hass: HomeAssistant, conn: connection.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Add a vehicle."""
    manager = _get_manager(hass)
    vehicle = VehicleRecord(
        vehicle_id=msg["vehicle_id"],
        name=msg["name"],
        odometer_source_type=msg["odometer_source_type"],
        odometer_entity=msg.get("odometer_entity"),
        manual_odometer=msg.get("manual_odometer"),
        due_soon_miles=msg.get("due_soon_miles", 250),
        notes=msg.get("notes", ""),
    )
    try:
        await manager.async_add_vehicle(vehicle)
    except ValueError as err:
        conn.send_error(msg["id"], "add_vehicle_failed", str(err))
        return
    conn.send_result(msg["id"], {"success": True})


@websocket_api.async_response
async def websocket_add_task(
    hass: HomeAssistant, conn: connection.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Add a task."""
    manager = _get_manager(hass)
    task = TaskRecord(
        task_id=msg.get("task_id", ""),
        vehicle_id=msg["vehicle_id"],
        title=msg["title"],
        interval_miles=msg.get("interval_miles"),
        interval_months=msg.get("interval_months"),
        interval_days=msg.get("interval_days"),
        due_soon_miles=msg.get("due_soon_miles"),
        last_service_mileage=msg.get("last_service_mileage"),
        last_service_date=msg.get("last_service_date"),
        category=msg.get("category"),
        icon=msg.get("icon"),
        notes=msg.get("notes", ""),
    )
    try:
        await manager.async_add_task(task)
    except ValueError as err:
        conn.send_error(msg["id"], "add_task_failed", str(err))
        return
    conn.send_result(msg["id"], {"success": True})


@websocket_api.async_response
async def websocket_delete_vehicle(
    hass: HomeAssistant, conn: connection.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Delete a vehicle and its tasks."""
    manager = _get_manager(hass)
    try:
        await manager.async_delete_vehicle(msg["vehicle_id"])
    except ValueError as err:
        conn.send_error(msg["id"], "delete_vehicle_failed", str(err))
        return
    conn.send_result(msg["id"], {"success": True})


@websocket_api.async_response
async def websocket_delete_task(
    hass: HomeAssistant, conn: connection.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Delete a task."""
    manager = _get_manager(hass)
    try:
        await manager.async_delete_task(msg["task_id"])
    except ValueError as err:
        conn.send_error(msg["id"], "delete_task_failed", str(err))
        return
    conn.send_result(msg["id"], {"success": True})


@websocket_api.async_response
async def websocket_update_task(
    hass: HomeAssistant, conn: connection.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Update a task."""
    manager = _get_manager(hass)
    updates: dict[str, Any] = {}
    for key in (
        "title",
        "interval_miles",
        "interval_months",
        "interval_days",
        "due_soon_miles",
        "last_service_mileage",
        "category",
        "icon",
        "notes",
        "next_due_mileage_override",
    ):
        if key in msg:
            updates[key] = msg[key]

    if msg.get("clear_interval_miles"):
        updates["interval_miles"] = None
    if msg.get("clear_interval_months"):
        updates["interval_months"] = None
    if msg.get("clear_interval_days"):
        updates["interval_days"] = None
    if msg.get("clear_next_due_mileage_override"):
        updates["next_due_mileage_override"] = None

    if "last_service_date" in msg:
        parsed_date = dt_util.parse_date(msg["last_service_date"])
        if parsed_date is None:
            conn.send_error(msg["id"], "invalid_date", "Invalid last_service_date")
            return
        updates["last_service_date"] = parsed_date.isoformat()

    if "next_due_date_override" in msg:
        parsed_date = dt_util.parse_date(msg["next_due_date_override"])
        if parsed_date is None:
            conn.send_error(msg["id"], "invalid_date", "Invalid next_due_date_override")
            return
        updates["next_due_date_override"] = parsed_date.isoformat()

    try:
        await manager.async_update_task(msg["task_id"], updates)
    except ValueError as err:
        conn.send_error(msg["id"], "update_task_failed", str(err))
        return
    conn.send_result(msg["id"], {"success": True})


@websocket_api.async_response
async def websocket_complete_task(
    hass: HomeAssistant, conn: connection.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Complete a task."""
    manager = _get_manager(hass)
    completed_date: date | None = None
    if msg.get("completed_date"):
        completed_date = dt_util.parse_date(msg["completed_date"])
        if completed_date is None:
            conn.send_error(msg["id"], "invalid_date", "Invalid completed_date")
            return
    try:
        await manager.async_mark_task_completed(
            msg["task_id"],
            completed_mileage=msg.get("completed_mileage"),
            completed_date=completed_date,
            cost=msg.get("cost"),
            notes=msg.get("notes", ""),
        )
    except ValueError as err:
        conn.send_error(msg["id"], "complete_task_failed", str(err))
        return
    conn.send_result(msg["id"], {"success": True})


@websocket_api.async_response
async def websocket_update_service_history(
    hass: HomeAssistant, conn: connection.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Update a service history record."""
    manager = _get_manager(hass)
    updates: dict[str, Any] = {}
    for key in ("task_title", "completed_mileage", "cost", "notes"):
        if key in msg:
            updates[key] = msg[key]
    if "completed_date" in msg:
        parsed_date = dt_util.parse_date(msg["completed_date"])
        if parsed_date is None:
            conn.send_error(msg["id"], "invalid_date", "Invalid completed_date")
            return
        updates["completed_date"] = parsed_date.isoformat()
    try:
        await manager.async_update_service_history(msg["service_id"], updates)
    except ValueError as err:
        conn.send_error(msg["id"], "update_service_history_failed", str(err))
        return
    conn.send_result(msg["id"], {"success": True})


@websocket_api.async_response
async def websocket_add_adhoc_service_event(
    hass: HomeAssistant, conn: connection.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Log an ad-hoc service event not tied to a scheduled task."""
    manager = _get_manager(hass)
    completed_date: date | None = None
    if msg.get("completed_date"):
        completed_date = dt_util.parse_date(msg["completed_date"])
        if completed_date is None:
            conn.send_error(msg["id"], "invalid_date", "Invalid completed_date")
            return
    try:
        record = await manager.async_add_adhoc_service_event(
            vehicle_id=msg["vehicle_id"],
            title=msg["title"],
            completed_mileage=msg.get("completed_mileage"),
            completed_date=completed_date,
            cost=msg.get("cost"),
            notes=msg.get("notes", ""),
            category=msg.get("category"),
        )
    except ValueError as err:
        conn.send_error(msg["id"], "add_adhoc_service_event_failed", str(err))
        return
    conn.send_result(msg["id"], {"success": True, "service_id": record.service_id})


@websocket_api.async_response
async def websocket_add_gas_purchase(
    hass: HomeAssistant, conn: connection.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Log a fuel fill-up."""
    manager = _get_manager(hass)
    try:
        record = await manager.async_add_gas_purchase(
            vehicle_id=msg["vehicle_id"],
            purchase_date=msg.get("purchase_date"),
            gallons=msg.get("gallons"),
            total_cost=msg.get("total_cost"),
            price_per_gallon=msg.get("price_per_gallon"),
            notes=msg.get("notes", ""),
        )
    except ValueError as err:
        conn.send_error(msg["id"], "add_gas_purchase_failed", str(err))
        return
    conn.send_result(msg["id"], {"success": True, "purchase_id": record.purchase_id})


@websocket_api.async_response
async def websocket_update_gas_purchase(
    hass: HomeAssistant, conn: connection.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Update a gas purchase record."""
    manager = _get_manager(hass)
    updates = {
        k: msg[k]
        for k in ("purchase_date", "gallons", "total_cost", "price_per_gallon", "mileage", "notes")
        if k in msg
    }
    try:
        await manager.async_update_gas_purchase(msg["purchase_id"], updates)
    except ValueError as err:
        conn.send_error(msg["id"], "update_gas_purchase_failed", str(err))
        return
    conn.send_result(msg["id"], {"success": True})


@websocket_api.async_response
async def websocket_delete_gas_purchase(
    hass: HomeAssistant, conn: connection.ActiveConnection, msg: dict[str, Any]
) -> None:
    """Delete a gas purchase record."""
    manager = _get_manager(hass)
    try:
        await manager.async_delete_gas_purchase(msg["purchase_id"])
    except ValueError as err:
        conn.send_error(msg["id"], "delete_gas_purchase_failed", str(err))
        return
    conn.send_result(msg["id"], {"success": True})


async def async_register_websockets(hass: HomeAssistant) -> None:
    """Register websocket commands."""
    websocket_api.async_register_command(
        hass,
        "vehicle_maintenance/get_dashboard",
        websocket_get_dashboard,
        messages.BASE_COMMAND_MESSAGE_SCHEMA.extend(
            {vol.Required("type"): "vehicle_maintenance/get_dashboard"}
        ),
    )
    websocket_api.async_register_command(
        hass,
        "vehicle_maintenance/add_vehicle",
        websocket_add_vehicle,
        messages.BASE_COMMAND_MESSAGE_SCHEMA.extend(
            {
                vol.Required("type"): "vehicle_maintenance/add_vehicle",
                vol.Required("vehicle_id"): str,
                vol.Required("name"): str,
                vol.Required("odometer_source_type"): vol.In([SOURCE_ENTITY, SOURCE_MANUAL]),
                vol.Optional("odometer_entity"): str,
                vol.Optional("manual_odometer"): vol.Coerce(float),
                vol.Optional("due_soon_miles"): vol.Coerce(int),
                vol.Optional("notes"): str,
            }
        ),
    )
    websocket_api.async_register_command(
        hass,
        "vehicle_maintenance/add_task",
        websocket_add_task,
        messages.BASE_COMMAND_MESSAGE_SCHEMA.extend(
            {
                vol.Required("type"): "vehicle_maintenance/add_task",
                vol.Required("vehicle_id"): str,
                vol.Required("title"): str,
                vol.Optional("task_id"): str,
                vol.Optional("interval_miles"): vol.Coerce(int),
                vol.Optional("interval_months"): vol.Coerce(int),
                vol.Optional("interval_days"): vol.Coerce(int),
                vol.Optional("due_soon_miles"): vol.Coerce(int),
                vol.Optional("last_service_mileage"): vol.Coerce(float),
                vol.Optional("last_service_date"): str,
                vol.Optional("category"): vol.In(TASK_CATEGORIES),
                vol.Optional("icon"): str,
                vol.Optional("notes"): str,
            }
        ),
    )
    websocket_api.async_register_command(
        hass,
        "vehicle_maintenance/delete_vehicle",
        websocket_delete_vehicle,
        messages.BASE_COMMAND_MESSAGE_SCHEMA.extend(
            {
                vol.Required("type"): "vehicle_maintenance/delete_vehicle",
                vol.Required("vehicle_id"): str,
            }
        ),
    )
    websocket_api.async_register_command(
        hass,
        "vehicle_maintenance/delete_task",
        websocket_delete_task,
        messages.BASE_COMMAND_MESSAGE_SCHEMA.extend(
            {
                vol.Required("type"): "vehicle_maintenance/delete_task",
                vol.Required("task_id"): str,
            }
        ),
    )
    websocket_api.async_register_command(
        hass,
        "vehicle_maintenance/update_task",
        websocket_update_task,
        messages.BASE_COMMAND_MESSAGE_SCHEMA.extend(
            {
                vol.Required("type"): "vehicle_maintenance/update_task",
                vol.Required("task_id"): str,
                vol.Optional("title"): str,
                vol.Optional("interval_miles"): vol.Coerce(int),
                vol.Optional("interval_months"): vol.Coerce(int),
                vol.Optional("interval_days"): vol.Coerce(int),
                vol.Optional("due_soon_miles"): vol.Coerce(int),
                vol.Optional("last_service_mileage"): vol.Coerce(float),
                vol.Optional("last_service_date"): str,
                vol.Optional("category"): vol.In(TASK_CATEGORIES),
                vol.Optional("icon"): str,
                vol.Optional("notes"): str,
                vol.Optional("next_due_mileage_override"): vol.Coerce(float),
                vol.Optional("next_due_date_override"): str,
                vol.Optional("clear_interval_miles", default=False): bool,
                vol.Optional("clear_interval_months", default=False): bool,
                vol.Optional("clear_interval_days", default=False): bool,
                vol.Optional("clear_next_due_mileage_override", default=False): bool,
                vol.Optional("clear_next_due_date_override", default=False): bool,
            }
        ),
    )
    websocket_api.async_register_command(
        hass,
        "vehicle_maintenance/complete_task",
        websocket_complete_task,
        messages.BASE_COMMAND_MESSAGE_SCHEMA.extend(
            {
                vol.Required("type"): "vehicle_maintenance/complete_task",
                vol.Required("task_id"): str,
                vol.Optional("completed_mileage"): vol.Coerce(float),
                vol.Optional("completed_date"): str,
                vol.Optional("cost"): vol.Coerce(float),
                vol.Optional("notes"): str,
            }
        ),
    )
    websocket_api.async_register_command(
        hass,
        "vehicle_maintenance/update_service_history",
        websocket_update_service_history,
        messages.BASE_COMMAND_MESSAGE_SCHEMA.extend(
            {
                vol.Required("type"): "vehicle_maintenance/update_service_history",
                vol.Required("service_id"): str,
                vol.Optional("task_title"): str,
                vol.Optional("completed_mileage"): vol.Coerce(float),
                vol.Optional("completed_date"): str,
                vol.Optional("cost"): vol.Coerce(float),
                vol.Optional("notes"): str,
            }
        ),
    )
    websocket_api.async_register_command(
        hass,
        "vehicle_maintenance/add_adhoc_service_event",
        websocket_add_adhoc_service_event,
        messages.BASE_COMMAND_MESSAGE_SCHEMA.extend(
            {
                vol.Required("type"): "vehicle_maintenance/add_adhoc_service_event",
                vol.Required("vehicle_id"): str,
                vol.Required("title"): str,
                vol.Optional("completed_mileage"): vol.Coerce(float),
                vol.Optional("completed_date"): str,
                vol.Optional("cost"): vol.Coerce(float),
                vol.Optional("notes"): str,
                vol.Optional("category"): vol.In(TASK_CATEGORIES),
            }
        ),
    )
    websocket_api.async_register_command(
        hass,
        "vehicle_maintenance/add_gas_purchase",
        websocket_add_gas_purchase,
        messages.BASE_COMMAND_MESSAGE_SCHEMA.extend(
            {
                vol.Required("type"): "vehicle_maintenance/add_gas_purchase",
                vol.Required("vehicle_id"): str,
                vol.Optional("purchase_date"): str,
                vol.Optional("gallons"): vol.Coerce(float),
                vol.Optional("total_cost"): vol.Coerce(float),
                vol.Optional("price_per_gallon"): vol.Coerce(float),
                vol.Optional("notes"): str,
            }
        ),
    )
    websocket_api.async_register_command(
        hass,
        "vehicle_maintenance/update_gas_purchase",
        websocket_update_gas_purchase,
        messages.BASE_COMMAND_MESSAGE_SCHEMA.extend(
            {
                vol.Required("type"): "vehicle_maintenance/update_gas_purchase",
                vol.Required("purchase_id"): str,
                vol.Optional("purchase_date"): str,
                vol.Optional("gallons"): vol.Coerce(float),
                vol.Optional("total_cost"): vol.Coerce(float),
                vol.Optional("price_per_gallon"): vol.Coerce(float),
                vol.Optional("mileage"): vol.Coerce(float),
                vol.Optional("notes"): str,
            }
        ),
    )
    websocket_api.async_register_command(
        hass,
        "vehicle_maintenance/delete_gas_purchase",
        websocket_delete_gas_purchase,
        messages.BASE_COMMAND_MESSAGE_SCHEMA.extend(
            {
                vol.Required("type"): "vehicle_maintenance/delete_gas_purchase",
                vol.Required("purchase_id"): str,
            }
        ),
    )
