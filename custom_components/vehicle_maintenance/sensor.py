"""Sensors for Vehicle Maintenance."""

from __future__ import annotations

from homeassistant.components.sensor import SensorDeviceClass, SensorEntity, SensorStateClass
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
    manager.add_vehicle_entities = async_add_entities

    entities = []
    for vehicle in manager.get_vehicle_records():
        entity = VehicleOdometerSensor(manager, vehicle.vehicle_id)
        manager.vehicle_entities[vehicle.vehicle_id] = entity
        entities.append(entity)

    async_add_entities(entities)


class VehicleOdometerSensor(SensorEntity):
    """Represent a vehicle odometer."""

    _attr_device_class = SensorDeviceClass.DISTANCE
    _attr_state_class = SensorStateClass.TOTAL_INCREASING
    _attr_native_unit_of_measurement = "mi"
    _attr_icon = "mdi:counter"

    def __init__(self, manager: VehicleMaintenanceManager, vehicle_id: str) -> None:
        self.manager = manager
        self.vehicle_id = vehicle_id

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.vehicle_id}_odometer"

    @property
    def name(self) -> str:
        vehicle = self.manager.get_vehicle(self.vehicle_id)
        return f"{vehicle.name} Odometer" if vehicle else self.vehicle_id

    @property
    def native_value(self) -> float | None:
        return self.manager.get_current_mileage(self.vehicle_id)

    @property
    def extra_state_attributes(self) -> dict:
        return self.manager.get_vehicle_sensor_attributes(self.vehicle_id)
