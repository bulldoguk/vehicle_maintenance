"""Runtime manager for Vehicle Maintenance."""

from __future__ import annotations

from dataclasses import replace
from datetime import date
import logging
from typing import Any

from dateutil.relativedelta import relativedelta
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util

from .const import (
    ATTR_CURRENT_MILEAGE,
    ATTR_DUE_REASON,
    ATTR_DUE_SOON_MILES,
    ATTR_INTERVAL_MILES,
    ATTR_INTERVAL_MONTHS,
    ATTR_IS_DUE_SOON,
    ATTR_LAST_SERVICE_DATE,
    ATTR_LAST_SERVICE_MILEAGE,
    ATTR_MILES_REMAINING,
    ATTR_MILES_SINCE_SERVICE,
    ATTR_NEXT_DUE_DATE,
    ATTR_NEXT_DUE_MILEAGE,
    ATTR_NOTES,
    ATTR_SOURCE_ENTITY,
    ATTR_SOURCE_TYPE,
    ATTR_VEHICLE_ID,
    ATTR_VEHICLE_NAME,
    SOURCE_ENTITY,
    SOURCE_MANUAL,
)
from .storage import TaskRecord, VehicleMaintenanceStore, VehicleRecord

_LOGGER = logging.getLogger(__name__)


class VehicleMaintenanceManager:
    """Manage records, entities, and live odometer updates."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.store = VehicleMaintenanceStore(hass)
        self.add_vehicle_entities = None
        self.add_task_entities = None
        self.vehicle_entities: dict[str, Any] = {}
        self.task_entities: dict[str, Any] = {}
        self._vehicle_unsubs: dict[str, Any] = {}

    async def async_initialize(self) -> None:
        await self.store.async_load()
        await self.async_rebuild_vehicle_listeners()

    async def async_unload(self) -> None:
        for unsub in self._vehicle_unsubs.values():
            unsub()
        self._vehicle_unsubs.clear()

    def get_vehicle(self, vehicle_id: str) -> VehicleRecord | None:
        return self.store.vehicles.get(vehicle_id)

    def get_task(self, task_id: str) -> TaskRecord | None:
        return self.store.tasks.get(task_id)

    def get_vehicle_records(self) -> list[VehicleRecord]:
        return list(self.store.vehicles.values())

    def get_task_records(self) -> list[TaskRecord]:
        return list(self.store.tasks.values())

    def get_tasks_for_vehicle(self, vehicle_id: str) -> list[TaskRecord]:
        return [
            task for task in self.store.tasks.values() if task.vehicle_id == vehicle_id
        ]

    def get_current_mileage(self, vehicle_id: str) -> float | None:
        vehicle = self.get_vehicle(vehicle_id)
        if vehicle is None:
            return None

        if vehicle.odometer_source_type == SOURCE_MANUAL:
            return vehicle.manual_odometer

        if vehicle.odometer_source_type != SOURCE_ENTITY or not vehicle.odometer_entity:
            return None

        state = self.hass.states.get(vehicle.odometer_entity)
        if state is None or state.state in {"unknown", "unavailable", ""}:
            return None

        try:
            return float(state.state)
        except ValueError:
            _LOGGER.warning(
                "Unable to parse odometer state for %s: %s",
                vehicle.odometer_entity,
                state.state,
            )
            return None

    def get_vehicle_sensor_attributes(self, vehicle_id: str) -> dict[str, Any]:
        vehicle = self.get_vehicle(vehicle_id)
        if vehicle is None:
            return {}

        return {
            ATTR_VEHICLE_ID: vehicle.vehicle_id,
            ATTR_VEHICLE_NAME: vehicle.name,
            ATTR_SOURCE_TYPE: vehicle.odometer_source_type,
            ATTR_SOURCE_ENTITY: vehicle.odometer_entity,
            ATTR_DUE_SOON_MILES: vehicle.due_soon_miles,
        }

    def get_task_state(self, task_id: str) -> dict[str, Any]:
        task = self.get_task(task_id)
        if task is None:
            return {"is_due": False, "attributes": {}}

        vehicle = self.get_vehicle(task.vehicle_id)
        current_mileage = self.get_current_mileage(task.vehicle_id)
        miles_since_service = (
            None
            if current_mileage is None
            or task.interval_miles is None
            or task.last_service_mileage is None
            else round(current_mileage - task.last_service_mileage, 1)
        )
        next_due_mileage = (
            None
            if task.interval_miles is None or task.last_service_mileage is None
            else round(task.last_service_mileage + task.interval_miles, 1)
        )
        miles_remaining = (
            None
            if current_mileage is None or next_due_mileage is None
            else round(next_due_mileage - current_mileage, 1)
        )

        next_due_date = None
        due_by_date = False
        if task.last_service_date and task.interval_months:
            parsed = dt_util.parse_date(task.last_service_date)
            if parsed:
                next_due_date = parsed + relativedelta(months=task.interval_months)
                due_by_date = date.today() >= next_due_date

        due_by_mileage = (
            current_mileage is not None
            and next_due_mileage is not None
            and current_mileage >= next_due_mileage
        )
        is_due = bool(due_by_mileage or due_by_date)

        if due_by_mileage and due_by_date:
            due_reason = "both"
        elif due_by_mileage:
            due_reason = "mileage"
        elif due_by_date:
            due_reason = "date"
        else:
            due_reason = "none"

        due_soon_miles = vehicle.due_soon_miles if vehicle else 250
        is_due_soon = (
            miles_remaining is not None
            and miles_remaining >= 0
            and miles_remaining <= due_soon_miles
            and not is_due
        )

        return {
            "is_due": is_due,
            "attributes": {
                ATTR_VEHICLE_ID: task.vehicle_id,
                ATTR_VEHICLE_NAME: vehicle.name if vehicle else task.vehicle_id,
                ATTR_CURRENT_MILEAGE: current_mileage,
                ATTR_LAST_SERVICE_MILEAGE: task.last_service_mileage,
                ATTR_MILES_SINCE_SERVICE: miles_since_service,
                ATTR_INTERVAL_MILES: task.interval_miles,
                ATTR_NEXT_DUE_MILEAGE: next_due_mileage,
                ATTR_MILES_REMAINING: miles_remaining,
                ATTR_LAST_SERVICE_DATE: task.last_service_date,
                ATTR_INTERVAL_MONTHS: task.interval_months,
                ATTR_NEXT_DUE_DATE: next_due_date.isoformat() if next_due_date else None,
                ATTR_DUE_REASON: due_reason,
                ATTR_DUE_SOON_MILES: due_soon_miles,
                ATTR_IS_DUE_SOON: is_due_soon,
                ATTR_NOTES: task.notes,
            },
        }

    async def async_add_vehicle(self, vehicle: VehicleRecord) -> None:
        self.store.vehicles[vehicle.vehicle_id] = vehicle
        await self.store.async_save()
        await self.async_rebuild_vehicle_listeners()
        if self.add_vehicle_entities:
            from .sensor import VehicleOdometerSensor

            entity = VehicleOdometerSensor(self, vehicle.vehicle_id)
            self.vehicle_entities[vehicle.vehicle_id] = entity
            self.add_vehicle_entities([entity])
        await self.async_refresh_vehicle(vehicle.vehicle_id)

    async def async_add_task(self, task: TaskRecord) -> None:
        self.store.tasks[task.task_id] = task
        await self.store.async_save()
        if self.add_task_entities:
            from .binary_sensor import VehicleMaintenanceTaskBinarySensor

            entity = VehicleMaintenanceTaskBinarySensor(self, task.task_id)
            self.task_entities[task.task_id] = entity
            self.add_task_entities([entity])
        await self.async_refresh_vehicle(task.vehicle_id)

    async def async_set_manual_odometer(self, vehicle_id: str, odometer: float) -> None:
        vehicle = self.get_vehicle(vehicle_id)
        if vehicle is None:
            raise ValueError(f"Unknown vehicle_id: {vehicle_id}")
        if vehicle.odometer_source_type != SOURCE_MANUAL:
            raise ValueError(f"Vehicle {vehicle_id} does not use a manual odometer")

        self.store.vehicles[vehicle_id] = replace(vehicle, manual_odometer=odometer)
        await self.store.async_save()
        await self.async_refresh_vehicle(vehicle_id)

    async def async_mark_task_completed(
        self,
        task_id: str,
        completed_mileage: float | None = None,
        completed_date: date | None = None,
    ) -> None:
        task = self.get_task(task_id)
        if task is None:
            raise ValueError(f"Unknown task_id: {task_id}")

        if completed_mileage is None:
            completed_mileage = self.get_current_mileage(task.vehicle_id)
        if completed_mileage is None:
            raise ValueError(
                f"No current mileage available for vehicle {task.vehicle_id}; completed_mileage is required"
            )

        completed_date = completed_date or date.today()
        self.store.tasks[task_id] = replace(
            task,
            last_service_mileage=completed_mileage,
            last_service_date=completed_date.isoformat(),
        )
        await self.store.async_save()
        await self.async_refresh_vehicle(task.vehicle_id)

    async def async_rebuild_vehicle_listeners(self) -> None:
        for unsub in self._vehicle_unsubs.values():
            unsub()
        self._vehicle_unsubs.clear()

        for vehicle in self.store.vehicles.values():
            if (
                vehicle.odometer_source_type == SOURCE_ENTITY
                and vehicle.odometer_entity
            ):
                self._vehicle_unsubs[vehicle.vehicle_id] = async_track_state_change_event(
                    self.hass,
                    [vehicle.odometer_entity],
                    self._make_vehicle_listener(vehicle.vehicle_id),
                )

    def _make_vehicle_listener(self, vehicle_id: str):
        @callback
        def _listener(event) -> None:  # noqa: ANN001
            self.hass.async_create_task(self.async_refresh_vehicle(vehicle_id))

        return _listener

    async def async_refresh_vehicle(self, vehicle_id: str) -> None:
        vehicle_entity = self.vehicle_entities.get(vehicle_id)
        if vehicle_entity is not None:
            vehicle_entity.async_write_ha_state()

        for task in self.get_tasks_for_vehicle(vehicle_id):
            task_entity = self.task_entities.get(task.task_id)
            if task_entity is not None:
                task_entity.async_write_ha_state()
