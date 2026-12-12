"""Binary sensors for Vehicle Maintenance."""

from __future__ import annotations

from homeassistant.components.binary_sensor import BinarySensorDeviceClass, BinarySensorEntity
from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers.entity_platform import AddEntitiesCallback

from .const import DOMAIN
from .coordinator import VehicleMaintenanceManager


async def async_setup_entry(
    hass: HomeAssistant,
    entry: ConfigEntry,
    async_add_entities: AddEntitiesCallback,
) -> None:
    manager: VehicleMaintenanceManager = hass.data[DOMAIN][entry.entry_id]
    manager.add_task_entities = async_add_entities

    entities = []
    for task in manager.get_task_records():
        entity = VehicleMaintenanceTaskBinarySensor(manager, task.task_id)
        manager.task_entities[task.task_id] = entity
        entities.append(entity)

    async_add_entities(entities)


class VehicleMaintenanceTaskBinarySensor(BinarySensorEntity):
    """Represent a vehicle maintenance task."""

    _attr_device_class = BinarySensorDeviceClass.PROBLEM

    def __init__(self, manager: VehicleMaintenanceManager, task_id: str) -> None:
        self.manager = manager
        self.task_id = task_id

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.task_id}"

    @property
    def name(self) -> str:
        task = self.manager.get_task(self.task_id)
        if task is None:
            return self.task_id
        vehicle = self.manager.get_vehicle(task.vehicle_id)
        vehicle_name = vehicle.name if vehicle else task.vehicle_id
        return f"{vehicle_name} {task.title}"

    @property
    def is_on(self) -> bool:
        return bool(self.manager.get_task_state(self.task_id)["is_due"])

    @property
    def icon(self) -> str | None:
        return self.manager.get_task_icon(self.task_id)

    @property
    def extra_state_attributes(self) -> dict:
        attrs = self.manager.get_task_state(self.task_id)["attributes"]
        attrs["task_id"] = self.task_id
        return attrs
