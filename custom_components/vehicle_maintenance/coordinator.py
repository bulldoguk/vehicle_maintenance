"""Runtime manager for Vehicle Maintenance."""

from __future__ import annotations

from dataclasses import replace
from datetime import date, timedelta
import logging
from typing import Any
from uuid import uuid4

from dateutil.relativedelta import relativedelta
from homeassistant.core import HomeAssistant, callback
from homeassistant.helpers.event import async_track_state_change_event
from homeassistant.util import dt as dt_util
from homeassistant.util import slugify

from .const import (
    ATTR_CURRENT_MILEAGE,
    ATTR_DAYS_REMAINING,
    ATTR_DUE_REASON,
    ATTR_DUE_SOON_DAYS,
    ATTR_DUE_SOON_MILES,
    ATTR_INTERVAL_DAYS,
    ATTR_INTERVAL_MILES,
    ATTR_INTERVAL_MONTHS,
    ATTR_IS_DUE_SOON,
    ATTR_IS_DUE_SOON_BY_DATE,
    ATTR_IS_DUE_SOON_BY_MILEAGE,
    ATTR_LAST_SERVICE_DATE,
    ATTR_LAST_SERVICE_MILEAGE,
    ATTR_MILES_REMAINING,
    ATTR_MILES_SINCE_SERVICE,
    ATTR_NEXT_DUE_DATE,
    ATTR_NEXT_DUE_DATE_OVERRIDE,
    ATTR_NEXT_DUE_MILEAGE,
    ATTR_NEXT_DUE_MILEAGE_OVERRIDE,
    ATTR_NEXT_DUE_TRIGGER,
    ATTR_NOTES,
    ATTR_ODOMETER_ERROR,
    ATTR_ODOMETER_STATUS,
    ATTR_SERVICE_HISTORY,
    ATTR_SERVICE_HISTORY_COUNT,
    ATTR_SERVICE_COST,
    ATTR_TASK_CATEGORY,
    ATTR_SOURCE_ENTITY,
    ATTR_SOURCE_TYPE,
    ATTR_VEHICLE_ID,
    ATTR_VEHICLE_NAME,
    DEFAULT_DUE_SOON_DAYS,
    SOURCE_ENTITY,
    SOURCE_MANUAL,
    TASK_CATEGORIES,
    TASK_CATEGORY_ICONS,
)
from .storage import (
    GasPurchaseRecord,
    ServiceHistoryRecord,
    TaskRecord,
    VehicleMaintenanceStore,
    VehicleRecord,
)

_LOGGER = logging.getLogger(__name__)


class VehicleMaintenanceManager:
    """Manage records, entities, and live odometer updates."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self.store = VehicleMaintenanceStore(hass)
        self.add_vehicle_entities = None
        self.add_task_entities = None
        self.add_number_entities = None
        self.add_date_entities = None
        self.add_button_entities = None
        self.add_text_entities = None
        self.add_select_entities = None
        self.form_entities: list[Any] = []
        self.vehicle_entities: dict[str, Any] = {}
        self.vehicle_number_entities: dict[str, list[Any]] = {}
        self.task_entities: dict[str, Any] = {}
        self.task_number_entities: dict[str, list[Any]] = {}
        self.task_date_entities: dict[str, list[Any]] = {}
        self.task_button_entities: dict[str, list[Any]] = {}
        self.task_text_entities: dict[str, list[Any]] = {}
        self.select_entities: list[Any] = []
        self.new_vehicle_id = ""
        self.new_vehicle_name = ""
        self.new_vehicle_source_type = SOURCE_ENTITY
        self.new_vehicle_odometer_entity = ""
        self.new_vehicle_manual_odometer = 0.0
        self.new_vehicle_due_soon_miles = 250
        self.new_task_vehicle_id: str | None = None
        self.new_task_title = ""
        self.new_task_interval_miles = 0
        self.new_task_interval_months = 0
        self.new_task_interval_days = 0
        self.new_task_due_soon_miles = 0
        self.new_task_last_service_mileage = 0.0
        self.new_task_last_service_date = date.today()
        self.new_task_notes = ""
        self.task_completion_mileage_overrides: dict[str, float] = {}
        self.task_completion_date_overrides: dict[str, date] = {}
        self._vehicle_unsubs: dict[str, Any] = {}

    async def async_initialize(self) -> None:
        await self.store.async_load()
        self._ensure_new_task_vehicle_selection()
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

    def get_service_history_records(self) -> list[ServiceHistoryRecord]:
        return list(self.store.service_history)

    def get_service_history_record(self, service_id: str) -> ServiceHistoryRecord | None:
        return next(
            (record for record in self.store.service_history if record.service_id == service_id),
            None,
        )

    def get_tasks_for_vehicle(self, vehicle_id: str) -> list[TaskRecord]:
        return [
            task for task in self.store.tasks.values() if task.vehicle_id == vehicle_id
        ]

    def _ensure_new_task_vehicle_selection(self) -> None:
        options = [vehicle.vehicle_id for vehicle in self.get_vehicle_records()]
        if not options:
            self.new_task_vehicle_id = None
            return
        if self.new_task_vehicle_id not in options:
            self.new_task_vehicle_id = options[0]

    def get_current_mileage(self, vehicle_id: str) -> float | None:
        return self.get_vehicle_odometer_details(vehicle_id).get("current_mileage")

    def get_vehicle_odometer_details(self, vehicle_id: str) -> dict[str, Any]:
        vehicle = self.get_vehicle(vehicle_id)
        if vehicle is None:
            return {
                "current_mileage": None,
                "status": "missing_vehicle",
                "error": f"Unknown vehicle_id: {vehicle_id}",
            }

        if vehicle.odometer_source_type == SOURCE_MANUAL:
            return {
                "current_mileage": vehicle.manual_odometer,
                "status": "ok" if vehicle.manual_odometer is not None else "missing_manual_value",
                "error": None
                if vehicle.manual_odometer is not None
                else f"Manual odometer is not set for vehicle {vehicle.vehicle_id}",
            }

        if vehicle.odometer_source_type != SOURCE_ENTITY or not vehicle.odometer_entity:
            return {
                "current_mileage": None,
                "status": "invalid_source",
                "error": f"Vehicle {vehicle.vehicle_id} does not have a valid odometer source configured",
            }

        state = self.hass.states.get(vehicle.odometer_entity)
        if state is None:
            return {
                "current_mileage": None,
                "status": "missing_entity",
                "error": f"Odometer entity not found: {vehicle.odometer_entity}",
            }
        if state.state in {"unknown", "unavailable", ""}:
            return {
                "current_mileage": None,
                "status": "entity_unavailable",
                "error": (
                    f"Odometer entity {vehicle.odometer_entity} is currently {state.state or 'empty'}"
                ),
            }

        try:
            mileage = float(state.state)
        except ValueError:
            _LOGGER.warning(
                "Unable to parse odometer state for %s: %s",
                vehicle.odometer_entity,
                state.state,
            )
            return {
                "current_mileage": None,
                "status": "non_numeric_state",
                "error": (
                    f"Odometer entity {vehicle.odometer_entity} has a non-numeric state: {state.state}"
                ),
            }
        if mileage < 0:
            return {
                "current_mileage": None,
                "status": "negative_state",
                "error": (
                    f"Odometer entity {vehicle.odometer_entity} has a negative value: {state.state}"
                ),
            }
        return {
            "current_mileage": mileage,
            "status": "ok",
            "error": None,
        }

    def validate_vehicle_odometer_entity(
        self, entity_id: str, *, require_numeric_state: bool
    ) -> None:
        state = self.hass.states.get(entity_id)
        if state is None:
            raise ValueError(f"Odometer entity not found: {entity_id}")
        if state.state in {"unknown", "unavailable", ""}:
            if require_numeric_state:
                raise ValueError(
                    f"Odometer entity {entity_id} is currently {state.state or 'empty'}"
                )
            return
        try:
            mileage = float(state.state)
        except ValueError as err:
            raise ValueError(
                f"Odometer entity {entity_id} has a non-numeric state: {state.state}"
            ) from err
        if mileage < 0:
            raise ValueError(
                f"Odometer entity {entity_id} has a negative value: {state.state}"
            )

    def get_vehicle_sensor_attributes(self, vehicle_id: str) -> dict[str, Any]:
        vehicle = self.get_vehicle(vehicle_id)
        if vehicle is None:
            return {}
        odometer = self.get_vehicle_odometer_details(vehicle_id)

        service_history = [
            {
                "service_id": record.service_id,
                "task_id": record.task_id,
                "task_title": record.task_title,
                "category": record.category,
                "completed_mileage": record.completed_mileage,
                "completed_date": record.completed_date,
                "cost": record.cost,
                "notes": record.notes,
                "created_at": record.created_at,
            }
            for record in self.store.service_history
            if record.vehicle_id == vehicle_id
        ]

        gas_purchases = [
            {
                "purchase_id": p.purchase_id,
                "purchase_date": p.purchase_date,
                "mileage": p.mileage,
                "gallons": p.gallons,
                "total_cost": p.total_cost,
                "price_per_gallon": p.price_per_gallon,
                "notes": p.notes,
            }
            for p in self.store.gas_purchases
            if p.vehicle_id == vehicle_id
        ]

        return {
            ATTR_VEHICLE_ID: vehicle.vehicle_id,
            ATTR_VEHICLE_NAME: vehicle.name,
            ATTR_SOURCE_TYPE: vehicle.odometer_source_type,
            ATTR_SOURCE_ENTITY: vehicle.odometer_entity,
            ATTR_CURRENT_MILEAGE: odometer.get("current_mileage"),
            ATTR_ODOMETER_STATUS: odometer.get("status"),
            ATTR_ODOMETER_ERROR: odometer.get("error"),
            ATTR_DUE_SOON_MILES: vehicle.due_soon_miles,
            ATTR_SERVICE_HISTORY: service_history[:5],
            ATTR_SERVICE_HISTORY_COUNT: len(service_history),
            "gas_purchases": gas_purchases[:60],
            "gas_purchase_count": len(gas_purchases),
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
            round(task.next_due_mileage_override, 1)
            if task.next_due_mileage_override is not None
            else None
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
        days_remaining = None
        if task.next_due_date_override:
            parsed_override = dt_util.parse_date(task.next_due_date_override)
            if parsed_override:
                next_due_date = parsed_override
                due_by_date = date.today() >= next_due_date
        else:
            candidates = []
            if task.last_service_date and task.interval_months:
                parsed = dt_util.parse_date(task.last_service_date)
                if parsed:
                    candidates.append(parsed + relativedelta(months=task.interval_months))
            if task.last_service_date and task.interval_days:
                parsed = dt_util.parse_date(task.last_service_date)
                if parsed:
                    candidates.append(parsed + timedelta(days=task.interval_days))
            if candidates:
                next_due_date = min(candidates)
                due_by_date = date.today() >= next_due_date
        if next_due_date is not None:
            days_remaining = (next_due_date - date.today()).days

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

        due_soon_miles = (
            task.due_soon_miles
            if task.due_soon_miles is not None
            else vehicle.due_soon_miles
            if vehicle
            else 250
        )
        is_due_soon_by_mileage = (
            miles_remaining is not None
            and miles_remaining >= 0
            and miles_remaining <= due_soon_miles
        )
        due_soon_days = 1 if task.interval_days is not None else DEFAULT_DUE_SOON_DAYS
        is_due_soon_by_date = (
            days_remaining is not None
            and days_remaining >= 0
            and days_remaining <= due_soon_days
        )
        is_due_soon = not is_due and (is_due_soon_by_mileage or is_due_soon_by_date)

        next_due_trigger = "none"
        mileage_progress = None
        if (
            task.interval_miles is not None
            and miles_since_service is not None
            and task.interval_miles > 0
        ):
            mileage_progress = miles_since_service / task.interval_miles

        date_progress = None
        if next_due_date is not None and task.last_service_date:
            last_service_date = dt_util.parse_date(task.last_service_date)
            if last_service_date is not None:
                total_days = (next_due_date - last_service_date).days
                elapsed_days = (date.today() - last_service_date).days
                if total_days > 0:
                    date_progress = elapsed_days / total_days

        if due_by_mileage and due_by_date:
            next_due_trigger = "both"
        elif due_by_mileage:
            next_due_trigger = "mileage"
        elif due_by_date:
            next_due_trigger = "date"
        elif mileage_progress is not None and date_progress is not None:
            if abs(mileage_progress - date_progress) < 0.05:
                next_due_trigger = "both"
            else:
                next_due_trigger = (
                    "mileage" if mileage_progress > date_progress else "date"
                )
        elif mileage_progress is not None:
            next_due_trigger = "mileage"
        elif date_progress is not None:
            next_due_trigger = "date"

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
                ATTR_NEXT_DUE_MILEAGE_OVERRIDE: task.next_due_mileage_override,
                ATTR_MILES_REMAINING: miles_remaining,
                ATTR_DAYS_REMAINING: days_remaining,
                ATTR_LAST_SERVICE_DATE: task.last_service_date,
                ATTR_INTERVAL_MONTHS: task.interval_months,
                ATTR_INTERVAL_DAYS: task.interval_days,
                ATTR_NEXT_DUE_DATE: next_due_date.isoformat() if next_due_date else None,
                ATTR_NEXT_DUE_DATE_OVERRIDE: task.next_due_date_override,
                ATTR_DUE_REASON: due_reason,
                ATTR_NEXT_DUE_TRIGGER: next_due_trigger,
                ATTR_DUE_SOON_MILES: due_soon_miles,
                ATTR_DUE_SOON_DAYS: due_soon_days,
                ATTR_IS_DUE_SOON: is_due_soon,
                ATTR_IS_DUE_SOON_BY_MILEAGE: is_due_soon_by_mileage and not is_due,
                ATTR_IS_DUE_SOON_BY_DATE: is_due_soon_by_date and not is_due,
                ATTR_NOTES: task.notes,
                ATTR_TASK_CATEGORY: task.category,
            },
        }

    def get_task_icon(self, task_id: str) -> str:
        task = self.get_task(task_id)
        if task is None:
            return "mdi:car-wrench"
        if task.icon:
            return task.icon
        if task.category and task.category in TASK_CATEGORY_ICONS:
            return TASK_CATEGORY_ICONS[task.category]
        return "mdi:car-wrench"

    async def async_add_vehicle(self, vehicle: VehicleRecord) -> None:
        vehicle_id = slugify(vehicle.vehicle_id)
        if not vehicle_id:
            raise ValueError("vehicle_id is required")
        if not vehicle.name.strip():
            raise ValueError("name is required")
        if vehicle.odometer_source_type == SOURCE_ENTITY and not vehicle.odometer_entity:
            raise ValueError("odometer_entity is required for entity-backed vehicles")
        if (
            vehicle.odometer_source_type == SOURCE_MANUAL
            and vehicle.manual_odometer is None
        ):
            raise ValueError("manual_odometer is required for manual vehicles")
        if vehicle.odometer_source_type == SOURCE_ENTITY:
            self.validate_vehicle_odometer_entity(
                vehicle.odometer_entity or "",
                require_numeric_state=False,
            )
        if self.get_vehicle(vehicle_id) is not None:
            raise ValueError(f"Vehicle already exists: {vehicle_id}")

        vehicle = replace(
            vehicle,
            vehicle_id=vehicle_id,
            name=vehicle.name.strip(),
            odometer_entity=(vehicle.odometer_entity or "").strip() or None,
            due_soon_miles=int(vehicle.due_soon_miles),
        )
        self.store.vehicles[vehicle.vehicle_id] = vehicle
        await self.store.async_save()
        await self.async_rebuild_vehicle_listeners()
        if self.add_vehicle_entities:
            from .sensor import VehicleOdometerSensor

            entity = VehicleOdometerSensor(self, vehicle.vehicle_id)
            self.vehicle_entities[vehicle.vehicle_id] = entity
            self.add_vehicle_entities([entity])
        if self.add_number_entities and vehicle.odometer_source_type == SOURCE_MANUAL:
            from .number import VehicleManualOdometerNumber

            entities = [VehicleManualOdometerNumber(self, vehicle.vehicle_id)]
            self.vehicle_number_entities[vehicle.vehicle_id] = entities
            self.add_number_entities(entities)
        await self.async_refresh_vehicle(vehicle.vehicle_id)
        self._ensure_new_task_vehicle_selection()
        await self.async_refresh_select_entities()
        await self.async_refresh_form_entities()

    async def async_add_task(self, task: TaskRecord) -> None:
        vehicle_id = slugify(task.vehicle_id)
        if not vehicle_id:
            raise ValueError("vehicle_id is required")
        vehicle = self.get_vehicle(vehicle_id)
        if vehicle is None:
            raise ValueError(f"Unknown vehicle_id: {vehicle_id}")
        title = task.title.strip()
        if not title:
            raise ValueError("title is required")
        interval_miles = task.interval_miles or None
        interval_months = task.interval_months or None
        interval_days = task.interval_days or None
        if interval_miles is None and interval_months is None and interval_days is None:
            raise ValueError("interval_miles, interval_months, or interval_days is required")

        task_id = slugify(task.task_id or f"{vehicle_id}_{title}")
        if self.get_task(task_id) is not None:
            raise ValueError(f"Task already exists: {task_id}")

        current_mileage = self.get_current_mileage(vehicle_id)
        last_service_mileage = task.last_service_mileage
        if last_service_mileage is None and interval_miles is not None:
            last_service_mileage = current_mileage
        if interval_miles is not None and last_service_mileage is None:
            odometer_error = self.get_vehicle_odometer_details(vehicle_id).get("error")
            raise ValueError(
                odometer_error
                or "last_service_mileage is required when current mileage is unavailable"
            )

        task = replace(
            task,
            task_id=task_id,
            vehicle_id=vehicle_id,
            title=title,
            interval_miles=interval_miles,
            due_soon_miles=(
                int(task.due_soon_miles) if task.due_soon_miles is not None else None
            ),
            interval_months=interval_months,
            interval_days=interval_days,
            last_service_mileage=last_service_mileage,
            last_service_date=task.last_service_date or date.today().isoformat(),
            category=task.category if task.category in TASK_CATEGORIES else None,
            icon=(task.icon or "").strip() or None,
            notes=task.notes.strip(),
        )
        self.store.tasks[task.task_id] = task
        await self.store.async_save()
        if self.add_task_entities:
            from .binary_sensor import VehicleMaintenanceTaskBinarySensor

            entity = VehicleMaintenanceTaskBinarySensor(self, task.task_id)
            self.task_entities[task.task_id] = entity
            self.add_task_entities([entity])
        if self.add_number_entities:
            from .number import (
                TaskCompletionMileageNumber,
                TaskIntervalDaysNumber,
                TaskIntervalMilesNumber,
                TaskIntervalMonthsNumber,
                TaskLastServiceMileageNumber,
                TaskDueSoonMilesNumber,
                TaskNextDueMileageOverrideNumber,
            )

            entities = [
                TaskIntervalMilesNumber(self, task.task_id),
                TaskIntervalMonthsNumber(self, task.task_id),
                TaskIntervalDaysNumber(self, task.task_id),
                TaskDueSoonMilesNumber(self, task.task_id),
                TaskLastServiceMileageNumber(self, task.task_id),
                TaskNextDueMileageOverrideNumber(self, task.task_id),
                TaskCompletionMileageNumber(self, task.task_id),
            ]
            self.task_number_entities[task.task_id] = entities
            self.add_number_entities(entities)
        if self.add_date_entities:
            from .date import (
                TaskCompletionDateEntity,
                TaskLastServiceDateEntity,
                TaskNextDueDateOverrideEntity,
            )

            entities = [
                TaskLastServiceDateEntity(self, task.task_id),
                TaskNextDueDateOverrideEntity(self, task.task_id),
                TaskCompletionDateEntity(self, task.task_id),
            ]
            self.task_date_entities[task.task_id] = entities
            self.add_date_entities(entities)
        if self.add_button_entities:
            from .button import (
                TaskClearNextDueOverrideButton,
                TaskDeleteButton,
                TaskMarkCompletedButton,
            )

            entities = [
                TaskMarkCompletedButton(self, task.task_id),
                TaskClearNextDueOverrideButton(self, task.task_id),
                TaskDeleteButton(self, task.task_id),
            ]
            self.task_button_entities[task.task_id] = entities
            self.add_button_entities(entities)
        if self.add_text_entities:
            from .text import TaskNotesText, TaskTitleText

            entities = [
                TaskTitleText(self, task.task_id),
                TaskNotesText(self, task.task_id),
            ]
            self.task_text_entities[task.task_id] = entities
            self.add_text_entities(entities)
        await self.async_refresh_vehicle(task.vehicle_id)
        await self.async_refresh_form_entities()

    def get_completion_mileage(self, task_id: str) -> float | None:
        if task_id in self.task_completion_mileage_overrides:
            return self.task_completion_mileage_overrides[task_id]

        task = self.get_task(task_id)
        if task is None:
            return None
        return self.get_current_mileage(task.vehicle_id)

    def get_completion_date(self, task_id: str) -> date:
        return self.task_completion_date_overrides.get(task_id, date.today())

    async def async_set_completion_mileage(self, task_id: str, value: float) -> None:
        task = self.get_task(task_id)
        if task is None:
            raise ValueError(f"Unknown task_id: {task_id}")

        self.task_completion_mileage_overrides[task_id] = float(value)
        await self.async_refresh_vehicle(task.vehicle_id)

    async def async_set_completion_date(self, task_id: str, value: date) -> None:
        task = self.get_task(task_id)
        if task is None:
            raise ValueError(f"Unknown task_id: {task_id}")

        self.task_completion_date_overrides[task_id] = value
        await self.async_refresh_vehicle(task.vehicle_id)

    def clear_completion_overrides(self, task_id: str) -> None:
        self.task_completion_mileage_overrides.pop(task_id, None)
        self.task_completion_date_overrides.pop(task_id, None)

    async def async_set_manual_odometer(self, vehicle_id: str, odometer: float) -> None:
        vehicle = self.get_vehicle(vehicle_id)
        if vehicle is None:
            raise ValueError(f"Unknown vehicle_id: {vehicle_id}")
        if vehicle.odometer_source_type != SOURCE_MANUAL:
            raise ValueError(f"Vehicle {vehicle_id} does not use a manual odometer")

        self.store.vehicles[vehicle_id] = replace(vehicle, manual_odometer=odometer)
        await self.store.async_save()
        await self.async_refresh_vehicle(vehicle_id)
        await self.async_refresh_form_entities()

    async def async_update_task(self, task_id: str, updates: dict[str, Any]) -> None:
        task = self.get_task(task_id)
        if task is None:
            raise ValueError(f"Unknown task_id: {task_id}")
        if not updates:
            raise ValueError("No task updates were provided")

        if "title" in updates:
            updates["title"] = str(updates["title"]).strip()
            if not updates["title"]:
                raise ValueError("title cannot be blank")
        if "notes" in updates:
            updates["notes"] = str(updates["notes"]).strip()
        if "due_soon_miles" in updates:
            due_soon_miles = updates["due_soon_miles"]
            if due_soon_miles in ("", None):
                updates["due_soon_miles"] = None
            else:
                updates["due_soon_miles"] = int(due_soon_miles)
                if updates["due_soon_miles"] < 0:
                    raise ValueError("due_soon_miles must be 0 or greater")
        if "icon" in updates:
            updates["icon"] = str(updates["icon"]).strip() or None
        if "category" in updates:
            category = updates["category"]
            if category in ("", None):
                updates["category"] = None
            elif category not in TASK_CATEGORIES:
                raise ValueError(f"Unsupported category: {category}")
        if "next_due_mileage_override" in updates:
            next_due_mileage_override = updates["next_due_mileage_override"]
            if next_due_mileage_override in ("", None):
                updates["next_due_mileage_override"] = None
            else:
                updates["next_due_mileage_override"] = float(next_due_mileage_override)
        if "next_due_date_override" in updates:
            next_due_date_override = updates["next_due_date_override"]
            if next_due_date_override in ("", None):
                updates["next_due_date_override"] = None
            elif dt_util.parse_date(str(next_due_date_override)) is None:
                raise ValueError(f"Invalid next_due_date_override: {next_due_date_override}")

        updated_task = replace(task, **updates)
        if (
            updated_task.interval_miles is None
            and updated_task.interval_months is None
            and updated_task.interval_days is None
        ):
            raise ValueError("A task must have interval_miles, interval_months, or interval_days")

        if (
            updated_task.interval_miles is not None
            and updated_task.last_service_mileage is None
        ):
            current_mileage = self.get_current_mileage(updated_task.vehicle_id)
            if current_mileage is None:
                odometer_error = self.get_vehicle_odometer_details(
                    updated_task.vehicle_id
                ).get("error")
                raise ValueError(
                    odometer_error
                    or "last_service_mileage is required when enabling mileage tracking without a current odometer value"
                )
            updated_task = replace(updated_task, last_service_mileage=current_mileage)

        if (
            updated_task.interval_months is not None
            and updated_task.last_service_date is None
        ):
            updated_task = replace(updated_task, last_service_date=date.today().isoformat())

        if (
            updated_task.next_due_mileage_override is not None
            and updated_task.interval_miles is None
        ):
            raise ValueError("next_due_mileage_override requires interval_miles")

        if (
            updated_task.next_due_date_override is not None
            and updated_task.interval_months is None
            and updated_task.interval_days is None
        ):
            raise ValueError("next_due_date_override requires interval_months or interval_days")

        self.store.tasks[task_id] = updated_task
        await self.store.async_save()
        await self.async_refresh_vehicle(updated_task.vehicle_id)

    async def async_mark_task_completed(
        self,
        task_id: str,
        completed_mileage: float | None = None,
        completed_date: date | None = None,
        cost: float | None = None,
        notes: str = "",
    ) -> None:
        task = self.get_task(task_id)
        if task is None:
            raise ValueError(f"Unknown task_id: {task_id}")

        if completed_mileage is None:
            completed_mileage = self.get_current_mileage(task.vehicle_id)
        if completed_mileage is None:
            odometer_error = self.get_vehicle_odometer_details(task.vehicle_id).get("error")
            raise ValueError(
                odometer_error
                or f"No current mileage available for vehicle {task.vehicle_id}; completed_mileage is required"
            )

        completed_date = completed_date or date.today()
        if cost is not None and cost < 0:
            raise ValueError("cost must be 0 or greater")
        vehicle = self.get_vehicle(task.vehicle_id)
        self.store.tasks[task_id] = replace(
            task,
            last_service_mileage=completed_mileage,
            last_service_date=completed_date.isoformat(),
            next_due_mileage_override=None,
            next_due_date_override=None,
        )
        self.store.service_history.insert(
            0,
            ServiceHistoryRecord(
                service_id=f"service_{uuid4().hex}",
                task_id=task.task_id,
                vehicle_id=task.vehicle_id,
                vehicle_name=vehicle.name if vehicle else task.vehicle_id,
                task_title=task.title,
                category=task.category,
                completed_mileage=completed_mileage,
                completed_date=completed_date.isoformat(),
                created_at=dt_util.utcnow().isoformat(),
                cost=cost,
                notes=notes.strip(),
            ),
        )
        self.clear_completion_overrides(task_id)
        await self.store.async_save()
        await self.async_refresh_vehicle(task.vehicle_id)

    async def async_confirm_task_completed(self, task_id: str) -> None:
        await self.async_mark_task_completed(
            task_id=task_id,
            completed_mileage=self.get_completion_mileage(task_id),
            completed_date=self.get_completion_date(task_id),
        )

    async def async_add_adhoc_service_event(
        self,
        vehicle_id: str,
        title: str,
        completed_mileage: float | None = None,
        completed_date: date | None = None,
        cost: float | None = None,
        notes: str = "",
        category: str | None = None,
    ) -> ServiceHistoryRecord:
        vehicle = self.get_vehicle(vehicle_id)
        if vehicle is None:
            raise ValueError(f"Unknown vehicle_id: {vehicle_id}")
        title = title.strip()
        if not title:
            raise ValueError("title cannot be blank")
        if cost is not None and cost < 0:
            raise ValueError("cost must be 0 or greater")
        record = ServiceHistoryRecord(
            service_id=f"service_{uuid4().hex}",
            vehicle_id=vehicle_id,
            vehicle_name=vehicle.name,
            task_title=title,
            task_id=None,
            category=category,
            completed_mileage=completed_mileage,
            completed_date=(completed_date or date.today()).isoformat(),
            created_at=dt_util.utcnow().isoformat(),
            cost=cost,
            notes=notes.strip(),
        )
        self.store.service_history.insert(0, record)
        await self.store.async_save()
        await self.async_refresh_vehicle(vehicle_id)
        return record

    async def async_update_service_history(
        self, service_id: str, updates: dict[str, Any]
    ) -> None:
        record = self.get_service_history_record(service_id)
        if record is None:
            raise ValueError(f"Unknown service_id: {service_id}")
        if not updates:
            raise ValueError("No service history updates were provided")

        normalized = dict(updates)
        if "task_title" in normalized:
            normalized["task_title"] = str(normalized["task_title"]).strip()
            if not normalized["task_title"]:
                raise ValueError("task_title cannot be blank")
        if "notes" in normalized:
            normalized["notes"] = str(normalized["notes"]).strip()
        if "cost" in normalized:
            cost = normalized["cost"]
            if cost in ("", None):
                normalized["cost"] = None
            else:
                normalized["cost"] = float(cost)
                if normalized["cost"] < 0:
                    raise ValueError("cost must be 0 or greater")
        if "completed_mileage" in normalized:
            mileage = normalized["completed_mileage"]
            if mileage in ("", None):
                normalized["completed_mileage"] = None
            else:
                normalized["completed_mileage"] = float(mileage)
        if "completed_date" in normalized:
            parsed = dt_util.parse_date(str(normalized["completed_date"]))
            if parsed is None:
                raise ValueError(f"Invalid completed_date: {normalized['completed_date']}")
            normalized["completed_date"] = parsed.isoformat()

        updated_record = replace(record, **normalized)
        self.store.service_history = [
            updated_record if item.service_id == service_id else item
            for item in self.store.service_history
        ]
        await self.store.async_save()
        await self.async_refresh_vehicle(updated_record.vehicle_id)

    async def async_delete_task(self, task_id: str) -> None:
        task = self.get_task(task_id)
        if task is None:
            raise ValueError(f"Unknown task_id: {task_id}")

        vehicle_id = task.vehicle_id
        self.store.tasks.pop(task_id, None)
        self.store.service_history = [
            record for record in self.store.service_history if record.task_id != task_id
        ]
        self.clear_completion_overrides(task_id)
        await self.store.async_save()

        task_entity = self.task_entities.pop(task_id, None)
        if task_entity is not None:
            await task_entity.async_remove(force_remove=True)

        for entity_map in (
            self.task_number_entities,
            self.task_date_entities,
            self.task_button_entities,
            self.task_text_entities,
        ):
            for entity in entity_map.pop(task_id, []):
                await entity.async_remove(force_remove=True)

        await self.async_refresh_vehicle(vehicle_id)
        await self.async_refresh_form_entities()

    async def async_delete_vehicle(self, vehicle_id: str) -> None:
        vehicle = self.get_vehicle(vehicle_id)
        if vehicle is None:
            raise ValueError(f"Unknown vehicle_id: {vehicle_id}")

        task_ids = [task.task_id for task in self.get_tasks_for_vehicle(vehicle_id)]
        task_id_set = set(task_ids)
        for task_id in task_ids:
            task = self.store.tasks.pop(task_id, None)
            if task is None:
                continue
            self.clear_completion_overrides(task_id)

            task_entity = self.task_entities.pop(task_id, None)
            if task_entity is not None:
                await task_entity.async_remove(force_remove=True)

            for entity_map in (
                self.task_number_entities,
                self.task_date_entities,
                self.task_button_entities,
                self.task_text_entities,
            ):
                for entity in entity_map.pop(task_id, []):
                    await entity.async_remove(force_remove=True)

        self.store.service_history = [
            record
            for record in self.store.service_history
            if record.vehicle_id != vehicle_id and record.task_id not in task_id_set
        ]

        self.store.vehicles.pop(vehicle_id, None)

        unsub = self._vehicle_unsubs.pop(vehicle_id, None)
        if unsub is not None:
            unsub()

        vehicle_entity = self.vehicle_entities.pop(vehicle_id, None)
        if vehicle_entity is not None:
            await vehicle_entity.async_remove(force_remove=True)
        for entity in self.vehicle_number_entities.pop(vehicle_id, []):
            await entity.async_remove(force_remove=True)

        self._ensure_new_task_vehicle_selection()
        await self.store.async_save()
        await self.async_refresh_select_entities()
        await self.async_refresh_form_entities()

    def get_gas_purchase(self, purchase_id: str) -> GasPurchaseRecord | None:
        return next(
            (r for r in self.store.gas_purchases if r.purchase_id == purchase_id), None
        )

    async def async_add_gas_purchase(
        self,
        vehicle_id: str,
        purchase_date: str | None = None,
        gallons: float | None = None,
        total_cost: float | None = None,
        price_per_gallon: float | None = None,
        notes: str = "",
    ) -> GasPurchaseRecord:
        vehicle = self.get_vehicle(vehicle_id)
        if vehicle is None:
            raise ValueError(f"Unknown vehicle_id: {vehicle_id}")

        if purchase_date is None:
            purchase_date = date.today().isoformat()

        # Compute missing price fields
        if total_cost is not None and gallons and price_per_gallon is None:
            price_per_gallon = round(total_cost / gallons, 4)
        elif price_per_gallon is not None and gallons and total_cost is None:
            total_cost = round(price_per_gallon * gallons, 2)

        # Read current odometer for this fill-up
        mileage = self.get_current_mileage(vehicle_id)

        # For manual odometer vehicles, only advance the odometer — never go backwards.
        # Multiple fill-ups at the same mileage are valid (odometer unchanged between trips).
        if (
            vehicle.odometer_source_type == SOURCE_MANUAL
            and mileage is not None
            and vehicle.manual_odometer is not None
            and mileage > vehicle.manual_odometer
        ):
            await self.async_set_manual_odometer(vehicle_id, mileage)

        record = GasPurchaseRecord(
            purchase_id=f"purchase_{uuid4().hex}",
            vehicle_id=vehicle_id,
            vehicle_name=vehicle.name,
            purchase_date=purchase_date,
            mileage=mileage,
            gallons=gallons,
            total_cost=total_cost,
            price_per_gallon=price_per_gallon,
            notes=notes.strip(),
            created_at=dt_util.utcnow().isoformat(),
        )
        self.store.gas_purchases.insert(0, record)
        await self.store.async_save()

        # Fire-and-forget sheet append — errors are logged but don't fail the service call
        if record.total_cost is not None:
            self.hass.async_create_task(
                self._async_append_gas_to_sheet(vehicle.name, record.total_cost, purchase_date)
            )

        return record

    async def _async_append_gas_to_sheet(
        self, vehicle_name: str, total_cost: float, purchase_date: str
    ) -> None:
        try:
            import asyncio as _asyncio
            script = "/config/shell_scripts/append_gas_to_sheet.py"
            proc = await _asyncio.create_subprocess_exec(
                "python3", script, vehicle_name, str(total_cost), purchase_date,
                stdout=_asyncio.subprocess.PIPE,
                stderr=_asyncio.subprocess.PIPE,
            )
            stdout, stderr = await _asyncio.wait_for(proc.communicate(), timeout=30)
            if proc.returncode == 2:
                # Key file not present — expected until auth is configured
                return
            if proc.returncode != 0:
                _LOGGER.warning(
                    "append_gas_to_sheet.py exited %d: %s",
                    proc.returncode,
                    stderr.decode("utf-8", errors="replace").strip(),
                )
            else:
                _LOGGER.debug(
                    "Gas purchase appended to sheet: %s",
                    stdout.decode("utf-8", errors="replace").strip(),
                )
        except Exception:  # noqa: BLE001
            _LOGGER.exception("Failed to append gas purchase to Google Sheet")

    async def async_update_gas_purchase(
        self, purchase_id: str, updates: dict[str, Any]
    ) -> None:
        record = self.get_gas_purchase(purchase_id)
        if record is None:
            raise ValueError(f"Unknown purchase_id: {purchase_id}")
        if not updates:
            raise ValueError("No updates provided")

        normalized: dict[str, Any] = {}
        for key in ("purchase_date", "notes"):
            if key in updates:
                normalized[key] = str(updates[key]).strip() or (record.purchase_date if key == "purchase_date" else "")
        for key in ("gallons", "total_cost", "price_per_gallon", "mileage"):
            if key in updates:
                val = updates[key]
                normalized[key] = float(val) if val not in ("", None) else None

        updated = replace(record, **normalized)

        # Recompute price_per_gallon if total_cost/gallons both present and ppg not explicitly set
        if (
            "price_per_gallon" not in normalized
            and updated.total_cost is not None
            and updated.gallons
        ):
            updated = replace(updated, price_per_gallon=round(updated.total_cost / updated.gallons, 4))

        self.store.gas_purchases = [
            updated if r.purchase_id == purchase_id else r
            for r in self.store.gas_purchases
        ]
        await self.store.async_save()

    async def async_delete_gas_purchase(self, purchase_id: str) -> None:
        if self.get_gas_purchase(purchase_id) is None:
            raise ValueError(f"Unknown purchase_id: {purchase_id}")
        self.store.gas_purchases = [
            r for r in self.store.gas_purchases if r.purchase_id != purchase_id
        ]
        await self.store.async_save()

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
        for entity in self.vehicle_number_entities.get(vehicle_id, []):
            entity.async_write_ha_state()

        for task in self.get_tasks_for_vehicle(vehicle_id):
            task_entity = self.task_entities.get(task.task_id)
            if task_entity is not None:
                task_entity.async_write_ha_state()
            for entity in self.task_number_entities.get(task.task_id, []):
                entity.async_write_ha_state()
            for entity in self.task_date_entities.get(task.task_id, []):
                entity.async_write_ha_state()
            for entity in self.task_button_entities.get(task.task_id, []):
                entity.async_write_ha_state()
            for entity in self.task_text_entities.get(task.task_id, []):
                entity.async_write_ha_state()

    async def async_refresh_select_entities(self) -> None:
        for entity in self.select_entities:
            entity.async_write_ha_state()

    async def async_refresh_form_entities(self) -> None:
        for entity in self.form_entities:
            entity.async_write_ha_state()

    async def async_set_new_vehicle_id(self, value: str) -> None:
        self.new_vehicle_id = value.strip()
        await self.async_refresh_form_entities()

    async def async_set_new_vehicle_name(self, value: str) -> None:
        self.new_vehicle_name = value.strip()
        await self.async_refresh_form_entities()

    async def async_set_new_vehicle_source_type(self, value: str) -> None:
        self.new_vehicle_source_type = value
        await self.async_refresh_form_entities()

    async def async_set_new_vehicle_odometer_entity(self, value: str) -> None:
        self.new_vehicle_odometer_entity = value.strip()
        await self.async_refresh_form_entities()

    async def async_set_new_vehicle_manual_odometer(self, value: float) -> None:
        self.new_vehicle_manual_odometer = float(value)
        await self.async_refresh_form_entities()

    async def async_set_new_vehicle_due_soon_miles(self, value: float) -> None:
        self.new_vehicle_due_soon_miles = int(value)
        await self.async_refresh_form_entities()

    async def async_clear_new_vehicle_form(self) -> None:
        self.new_vehicle_id = ""
        self.new_vehicle_name = ""
        self.new_vehicle_source_type = SOURCE_ENTITY
        self.new_vehicle_odometer_entity = ""
        self.new_vehicle_manual_odometer = 0.0
        self.new_vehicle_due_soon_miles = 250
        await self.async_refresh_form_entities()
        await self.async_refresh_select_entities()

    async def async_submit_new_vehicle_form(self) -> None:
        source_type = self.new_vehicle_source_type
        vehicle = VehicleRecord(
            vehicle_id=self.new_vehicle_id,
            name=self.new_vehicle_name,
            odometer_source_type=source_type,
            odometer_entity=self.new_vehicle_odometer_entity or None,
            manual_odometer=(
                self.new_vehicle_manual_odometer if source_type == SOURCE_MANUAL else None
            ),
            due_soon_miles=self.new_vehicle_due_soon_miles,
        )
        await self.async_add_vehicle(vehicle)
        await self.async_clear_new_vehicle_form()

    async def async_set_new_task_title(self, value: str) -> None:
        self.new_task_title = value.strip()
        await self.async_refresh_form_entities()

    async def async_set_new_task_interval_miles(self, value: float) -> None:
        self.new_task_interval_miles = int(value)
        await self.async_refresh_form_entities()

    async def async_set_new_task_interval_months(self, value: float) -> None:
        self.new_task_interval_months = int(value)
        await self.async_refresh_form_entities()

    async def async_set_new_task_interval_days(self, value: float) -> None:
        self.new_task_interval_days = int(value)
        await self.async_refresh_form_entities()

    async def async_set_new_task_due_soon_miles(self, value: float) -> None:
        self.new_task_due_soon_miles = int(value)
        await self.async_refresh_form_entities()

    async def async_set_new_task_last_service_mileage(self, value: float) -> None:
        self.new_task_last_service_mileage = float(value)
        await self.async_refresh_form_entities()

    async def async_set_new_task_last_service_date(self, value: date) -> None:
        self.new_task_last_service_date = value
        await self.async_refresh_form_entities()

    async def async_set_new_task_notes(self, value: str) -> None:
        self.new_task_notes = value
        await self.async_refresh_form_entities()

    async def async_clear_new_task_form(self) -> None:
        self._ensure_new_task_vehicle_selection()
        self.new_task_title = ""
        self.new_task_interval_miles = 0
        self.new_task_interval_months = 0
        self.new_task_interval_days = 0
        self.new_task_due_soon_miles = 0
        self.new_task_last_service_mileage = 0.0
        self.new_task_last_service_date = date.today()
        self.new_task_notes = ""
        await self.async_refresh_form_entities()
        await self.async_refresh_select_entities()

    async def async_submit_new_task_form(self) -> None:
        self._ensure_new_task_vehicle_selection()
        task = TaskRecord(
            task_id="",
            vehicle_id=self.new_task_vehicle_id or "",
            title=self.new_task_title,
            interval_miles=self.new_task_interval_miles or None,
            interval_months=self.new_task_interval_months or None,
            interval_days=self.new_task_interval_days or None,
            due_soon_miles=self.new_task_due_soon_miles or None,
            last_service_mileage=(
                self.new_task_last_service_mileage
                if self.new_task_last_service_mileage > 0
                else None
            ),
            last_service_date=self.new_task_last_service_date.isoformat(),
            notes=self.new_task_notes,
        )
        await self.async_add_task(task)
        await self.async_clear_new_task_form()
