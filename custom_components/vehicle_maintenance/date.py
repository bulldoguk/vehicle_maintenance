"""Date entities for Vehicle Maintenance."""

from __future__ import annotations

from datetime import date

from homeassistant.components.date import DateEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback
from homeassistant.util import dt as dt_util

from .const import DOMAIN
from .coordinator import VehicleMaintenanceManager


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up date entities."""
    manager: VehicleMaintenanceManager = hass.data[DOMAIN][entry.entry_id]
    manager.add_date_entities = async_add_entities

    entities: list[DateEntity] = []
    form_entities = [NewTaskLastServiceDateEntity(manager)]
    manager.form_entities.extend(form_entities)
    entities.extend(form_entities)
    for task in manager.get_task_records():
        task_entities = [
            TaskLastServiceDateEntity(manager, task.task_id),
            TaskNextDueDateOverrideEntity(manager, task.task_id),
            TaskCompletionDateEntity(manager, task.task_id),
        ]
        manager.task_date_entities[task.task_id] = task_entities
        entities.extend(task_entities)

    async_add_entities(entities)


class TaskLastServiceDateEntity(DateEntity):
    """Editable last-service date."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:calendar-edit"

    def __init__(self, manager: VehicleMaintenanceManager, task_id: str) -> None:
        self.manager = manager
        self.task_id = task_id

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.task_id}_last_service_date"

    @property
    def name(self) -> str:
        task = self.manager.get_task(self.task_id)
        if task is None:
            return self.task_id
        vehicle = self.manager.get_vehicle(task.vehicle_id)
        vehicle_name = vehicle.name if vehicle else task.vehicle_id
        return f"{vehicle_name} {task.title} Last Service Date"

    @property
    def extra_state_attributes(self) -> dict:
        task = self.manager.get_task(self.task_id)
        if task is None:
            return {}
        return {
            "vehicle_id": task.vehicle_id,
            "task_id": task.task_id,
            "flow": "task_editor",
            "editor_field": "last_service_date",
        }

    @property
    def native_value(self) -> date | None:
        task = self.manager.get_task(self.task_id)
        if task is None or task.last_service_date is None:
            return None
        return dt_util.parse_date(task.last_service_date)

    async def async_set_value(self, value: date) -> None:
        await self.manager.async_update_task(
            self.task_id,
            {"last_service_date": value.isoformat()},
        )


class NewTaskLastServiceDateEntity(DateEntity):
    """Date picker for the add-maintenance form."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:calendar-plus"

    def __init__(self, manager: VehicleMaintenanceManager) -> None:
        self.manager = manager

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_new_task_last_service_date"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance New Task Last Service Date"

    @property
    def native_value(self) -> date:
        return self.manager.new_task_last_service_date

    async def async_set_value(self, value: date) -> None:
        await self.manager.async_set_new_task_last_service_date(value)


class TaskCompletionDateEntity(DateEntity):
    """Draft completion date used by the confirmation flow."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:calendar-check"

    def __init__(self, manager: VehicleMaintenanceManager, task_id: str) -> None:
        self.manager = manager
        self.task_id = task_id

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.task_id}_completion_date"

    @property
    def name(self) -> str:
        task = self.manager.get_task(self.task_id)
        if task is None:
            return self.task_id
        vehicle = self.manager.get_vehicle(task.vehicle_id)
        vehicle_name = vehicle.name if vehicle else task.vehicle_id
        return f"{vehicle_name} {task.title} Completion Date"

    @property
    def available(self) -> bool:
        return self.manager.get_task(self.task_id) is not None

    @property
    def extra_state_attributes(self) -> dict:
        task = self.manager.get_task(self.task_id)
        return (
            {}
            if task is None
            else {
                "vehicle_id": task.vehicle_id,
                "task_id": task.task_id,
                "flow": "completion_confirmation",
            }
        )

    @property
    def native_value(self) -> date:
        return self.manager.get_completion_date(self.task_id)

    async def async_set_value(self, value: date) -> None:
        await self.manager.async_set_completion_date(self.task_id, value)


class TaskNextDueDateOverrideEntity(DateEntity):
    """Optional one-time next due date override."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:calendar-clock"

    def __init__(self, manager: VehicleMaintenanceManager, task_id: str) -> None:
        self.manager = manager
        self.task_id = task_id

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.task_id}_next_due_date_override"

    @property
    def name(self) -> str:
        task = self.manager.get_task(self.task_id)
        if task is None:
            return self.task_id
        vehicle = self.manager.get_vehicle(task.vehicle_id)
        vehicle_name = vehicle.name if vehicle else task.vehicle_id
        return f"{vehicle_name} {task.title} Next Due Date Override"

    @property
    def available(self) -> bool:
        task = self.manager.get_task(self.task_id)
        return task is not None and task.interval_months is not None

    @property
    def extra_state_attributes(self) -> dict:
        task = self.manager.get_task(self.task_id)
        return (
            {}
            if task is None
            else {
                "vehicle_id": task.vehicle_id,
                "task_id": task.task_id,
                "flow": "task_editor",
                "editor_field": "next_due_date_override",
                "override_scope": "next_service_only",
            }
        )

    @property
    def native_value(self) -> date | None:
        task = self.manager.get_task(self.task_id)
        if task is None or task.next_due_date_override is None:
            return None
        return dt_util.parse_date(task.next_due_date_override)

    async def async_set_value(self, value: date) -> None:
        await self.manager.async_update_task(
            self.task_id,
            {"next_due_date_override": value.isoformat()},
        )
