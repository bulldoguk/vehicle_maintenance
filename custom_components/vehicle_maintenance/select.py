"""Select entities for Vehicle Maintenance."""

from __future__ import annotations

from homeassistant.components.select import SelectEntity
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
    """Set up select entities."""
    manager: VehicleMaintenanceManager = hass.data[DOMAIN][entry.entry_id]
    manager.add_select_entities = async_add_entities

    entities: list[SelectEntity] = [
        NewVehicleSourceTypeSelect(manager),
        NewTaskVehicleSelect(manager),
    ]
    manager.select_entities = entities
    manager.form_entities.extend(entities)
    async_add_entities(entities)


class NewVehicleSourceTypeSelect(SelectEntity):
    """Dashboard selector for a new vehicle's odometer source."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:source-branch"

    def __init__(self, manager: VehicleMaintenanceManager) -> None:
        self.manager = manager

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_new_vehicle_source_type"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance New Vehicle Source Type"

    @property
    def options(self) -> list[str]:
        return ["entity", "manual"]

    @property
    def current_option(self) -> str:
        return self.manager.new_vehicle_source_type

    async def async_select_option(self, option: str) -> None:
        if option not in self.options:
            raise ValueError(f"Unknown source type: {option}")
        await self.manager.async_set_new_vehicle_source_type(option)


class NewTaskVehicleSelect(SelectEntity):
    """Dashboard selector for choosing the target vehicle for a new task."""

    _attr_entity_category = EntityCategory.CONFIG
    _attr_icon = "mdi:car-select"

    def __init__(self, manager: VehicleMaintenanceManager) -> None:
        self.manager = manager

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_new_task_vehicle"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance New Task Vehicle"

    @property
    def options(self) -> list[str]:
        return [vehicle.vehicle_id for vehicle in self.manager.get_vehicle_records()]

    @property
    def current_option(self) -> str | None:
        options = self.options
        if not options:
            return None
        if self.manager.new_task_vehicle_id in options:
            return self.manager.new_task_vehicle_id
        return options[0]

    @property
    def available(self) -> bool:
        return bool(self.options)

    async def async_select_option(self, option: str) -> None:
        if option not in self.options:
            raise ValueError(f"Unknown vehicle option: {option}")
        self.manager.new_task_vehicle_id = option
        await self.manager.async_refresh_select_entities()
