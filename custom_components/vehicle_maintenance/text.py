"""Text entities for Vehicle Maintenance."""

from __future__ import annotations

from homeassistant.components.text import TextEntity, TextMode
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
    """Set up text entities."""
    manager: VehicleMaintenanceManager = hass.data[DOMAIN][entry.entry_id]
    manager.add_text_entities = async_add_entities

    entities: list[TextEntity] = []
    form_entities = [
        NewVehicleIdText(manager),
        NewVehicleNameText(manager),
        NewVehicleOdometerEntityText(manager),
        NewTaskTitleText(manager),
        NewTaskNotesText(manager),
    ]
    manager.form_entities.extend(form_entities)
    entities.extend(form_entities)
    for task in manager.get_task_records():
        task_entities = [
            TaskTitleText(manager, task.task_id),
            TaskNotesText(manager, task.task_id),
        ]
        manager.task_text_entities[task.task_id] = task_entities
        entities.extend(task_entities)

    async_add_entities(entities)


class TaskTextEntity(TextEntity):
    """Base class for task-backed text entities."""

    _attr_mode = TextMode.TEXT
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, manager: VehicleMaintenanceManager, task_id: str) -> None:
        self.manager = manager
        self.task_id = task_id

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
                "flow": "task_editor",
            }
        )

    def _task_name(self) -> str:
        task = self.manager.get_task(self.task_id)
        if task is None:
            return self.task_id
        vehicle = self.manager.get_vehicle(task.vehicle_id)
        vehicle_name = vehicle.name if vehicle else task.vehicle_id
        return f"{vehicle_name} {task.title}"


class FormTextEntity(TextEntity):
    """Base class for dashboard form text entities."""

    _attr_mode = TextMode.TEXT
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, manager: VehicleMaintenanceManager) -> None:
        self.manager = manager


class NewVehicleIdText(FormTextEntity):
    _attr_native_max = 64
    _attr_icon = "mdi:identifier"

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_new_vehicle_id"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance New Vehicle ID"

    @property
    def native_value(self) -> str:
        return self.manager.new_vehicle_id

    async def async_set_value(self, value: str) -> None:
        await self.manager.async_set_new_vehicle_id(value)


class NewVehicleNameText(FormTextEntity):
    _attr_native_max = 64
    _attr_icon = "mdi:card-text-outline"

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_new_vehicle_name"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance New Vehicle Name"

    @property
    def native_value(self) -> str:
        return self.manager.new_vehicle_name

    async def async_set_value(self, value: str) -> None:
        await self.manager.async_set_new_vehicle_name(value)


class NewVehicleOdometerEntityText(FormTextEntity):
    _attr_native_max = 255
    _attr_icon = "mdi:counter"

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_new_vehicle_odometer_entity"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance New Vehicle Odometer Entity"

    @property
    def native_value(self) -> str:
        return self.manager.new_vehicle_odometer_entity

    async def async_set_value(self, value: str) -> None:
        await self.manager.async_set_new_vehicle_odometer_entity(value)


class NewTaskTitleText(FormTextEntity):
    _attr_native_max = 120
    _attr_icon = "mdi:format-title"

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_new_task_title"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance New Task Title"

    @property
    def native_value(self) -> str:
        return self.manager.new_task_title

    async def async_set_value(self, value: str) -> None:
        await self.manager.async_set_new_task_title(value)


class NewTaskNotesText(FormTextEntity):
    _attr_native_max = 1024
    _attr_icon = "mdi:note-text-outline"

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_new_task_notes"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance New Task Notes"

    @property
    def native_value(self) -> str:
        return self.manager.new_task_notes

    async def async_set_value(self, value: str) -> None:
        await self.manager.async_set_new_task_notes(value)


class TaskTitleText(TaskTextEntity):
    """Editable task title."""

    _attr_native_max = 120
    _attr_icon = "mdi:format-title"

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.task_id}_title"

    @property
    def name(self) -> str:
        return f"{self._task_name()} Title"

    @property
    def extra_state_attributes(self) -> dict:
        attrs = super().extra_state_attributes
        attrs["editor_field"] = "title"
        return attrs

    @property
    def native_value(self) -> str:
        task = self.manager.get_task(self.task_id)
        return "" if task is None else task.title

    async def async_set_value(self, value: str) -> None:
        title = value.strip()
        if not title:
            raise ValueError("title cannot be blank")
        await self.manager.async_update_task(self.task_id, {"title": title})


class TaskNotesText(TaskTextEntity):
    """Editable task notes."""

    _attr_native_max = 1024
    _attr_icon = "mdi:note-text-outline"

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.task_id}_notes"

    @property
    def name(self) -> str:
        return f"{self._task_name()} Notes"

    @property
    def extra_state_attributes(self) -> dict:
        attrs = super().extra_state_attributes
        attrs["editor_field"] = "notes"
        return attrs

    @property
    def native_value(self) -> str:
        task = self.manager.get_task(self.task_id)
        return "" if task is None else task.notes

    async def async_set_value(self, value: str) -> None:
        await self.manager.async_update_task(self.task_id, {"notes": value})
