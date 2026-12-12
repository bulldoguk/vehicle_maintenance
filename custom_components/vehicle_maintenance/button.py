"""Button entities for Vehicle Maintenance."""

from __future__ import annotations

from homeassistant.components.button import ButtonEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity import EntityCategory
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import VehicleMaintenanceManager


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    """Set up button entities."""
    manager: VehicleMaintenanceManager = hass.data[DOMAIN][entry.entry_id]
    manager.add_button_entities = async_add_entities

    entities: list[ButtonEntity] = []
    form_entities = [
        AddNewVehicleButton(manager),
        ClearNewVehicleFormButton(manager),
        AddNewTaskButton(manager),
        ClearNewTaskFormButton(manager),
    ]
    manager.form_entities.extend(form_entities)
    entities.extend(form_entities)
    for task in manager.get_task_records():
        task_entities = [
            TaskMarkCompletedButton(manager, task.task_id),
            TaskClearNextDueOverrideButton(manager, task.task_id),
            TaskDeleteButton(manager, task.task_id),
        ]
        manager.task_button_entities[task.task_id] = task_entities
        entities.extend(task_entities)

    async_add_entities(entities)


class TaskMarkCompletedButton(ButtonEntity):
    """Button to confirm task completion using draft values."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:check-circle-outline"

    def __init__(self, manager: VehicleMaintenanceManager, task_id: str) -> None:
        self.manager = manager
        self.task_id = task_id

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.task_id}_mark_completed"

    @property
    def name(self) -> str:
        task = self.manager.get_task(self.task_id)
        if task is None:
            return self.task_id
        vehicle = self.manager.get_vehicle(task.vehicle_id)
        vehicle_name = vehicle.name if vehicle else task.vehicle_id
        return f"{vehicle_name} {task.title} Confirm Completion"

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
                "completed_mileage": self.manager.get_completion_mileage(task.task_id),
                "completed_date": self.manager.get_completion_date(task.task_id).isoformat(),
            }
        )

    async def async_press(self) -> None:
        await self.manager.async_confirm_task_completed(self.task_id)


class FormButtonEntity(ButtonEntity):
    """Base class for dashboard form buttons."""

    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, manager: VehicleMaintenanceManager) -> None:
        self.manager = manager


class AddNewVehicleButton(FormButtonEntity):
    _attr_icon = "mdi:car-plus"

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_add_new_vehicle"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance Add New Vehicle"

    async def async_press(self) -> None:
        await self.manager.async_submit_new_vehicle_form()


class ClearNewVehicleFormButton(FormButtonEntity):
    _attr_icon = "mdi:close-circle-outline"

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_clear_new_vehicle_form"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance Clear New Vehicle Form"

    async def async_press(self) -> None:
        await self.manager.async_clear_new_vehicle_form()


class AddNewTaskButton(FormButtonEntity):
    _attr_icon = "mdi:wrench-plus"

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_add_new_task"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance Add New Task"

    async def async_press(self) -> None:
        await self.manager.async_submit_new_task_form()


class ClearNewTaskFormButton(FormButtonEntity):
    _attr_icon = "mdi:close-circle-outline"

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_clear_new_task_form"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance Clear New Task Form"

    async def async_press(self) -> None:
        await self.manager.async_clear_new_task_form()


class TaskDeleteButton(ButtonEntity):
    """Button to delete a maintenance task."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:trash-can-outline"

    def __init__(self, manager: VehicleMaintenanceManager, task_id: str) -> None:
        self.manager = manager
        self.task_id = task_id

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.task_id}_delete_task"

    @property
    def name(self) -> str:
        task = self.manager.get_task(self.task_id)
        if task is None:
            return self.task_id
        vehicle = self.manager.get_vehicle(task.vehicle_id)
        vehicle_name = vehicle.name if vehicle else task.vehicle_id
        return f"{vehicle_name} {task.title} Delete Task"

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
                "editor_action": "delete_task",
            }
        )

    async def async_press(self) -> None:
        await self.manager.async_delete_task(self.task_id)


class TaskClearNextDueOverrideButton(ButtonEntity):
    """Button to clear one-time next-service overrides."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:map-marker-remove-outline"

    def __init__(self, manager: VehicleMaintenanceManager, task_id: str) -> None:
        self.manager = manager
        self.task_id = task_id

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.task_id}_clear_next_due_override"

    @property
    def name(self) -> str:
        task = self.manager.get_task(self.task_id)
        if task is None:
            return self.task_id
        vehicle = self.manager.get_vehicle(task.vehicle_id)
        vehicle_name = vehicle.name if vehicle else task.vehicle_id
        return f"{vehicle_name} {task.title} Clear Next Due Override"

    @property
    def available(self) -> bool:
        task = self.manager.get_task(self.task_id)
        return task is not None and (
            task.next_due_mileage_override is not None
            or task.next_due_date_override is not None
        )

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
                "editor_action": "clear_next_due_override",
            }
        )

    async def async_press(self) -> None:
        await self.manager.async_update_task(
            self.task_id,
            {
                "next_due_mileage_override": None,
                "next_due_date_override": None,
            },
        )
