"""Storage for Vehicle Maintenance."""

from __future__ import annotations

from dataclasses import asdict, dataclass

from homeassistant.core import HomeAssistant
from homeassistant.helpers import storage

from .const import STORAGE_KEY, STORAGE_VERSION


@dataclass(slots=True)
class VehicleRecord:
    vehicle_id: str
    name: str
    odometer_source_type: str
    odometer_entity: str | None = None
    manual_odometer: float | None = None
    due_soon_miles: int = 250
    unit: str = "mi"
    notes: str = ""


@dataclass(slots=True)
class TaskRecord:
    task_id: str
    vehicle_id: str
    title: str
    interval_miles: int | None = None
    last_service_mileage: float | None = None
    last_service_date: str | None = None
    interval_months: int | None = None
    icon: str | None = None
    notes: str = ""


class VehicleMaintenanceStore:
    """Persistence for vehicles and tasks."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store = storage.Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.vehicles: dict[str, VehicleRecord] = {}
        self.tasks: dict[str, TaskRecord] = {}

    async def async_load(self) -> None:
        data = await self._store.async_load()
        if not data:
            return

        self.vehicles = {
            item["vehicle_id"]: VehicleRecord(**item)
            for item in data.get("vehicles", [])
        }
        self.tasks = {
            item["task_id"]: TaskRecord(**item)
            for item in data.get("tasks", [])
        }

    async def async_save(self) -> None:
        await self._store.async_save(
            {
                "vehicles": [asdict(vehicle) for vehicle in self.vehicles.values()],
                "tasks": [asdict(task) for task in self.tasks.values()],
            }
        )
