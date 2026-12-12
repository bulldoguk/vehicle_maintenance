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
    due_soon_miles: int | None = None
    last_service_mileage: float | None = None
    last_service_date: str | None = None
    interval_months: int | None = None
    interval_days: int | None = None
    next_due_mileage_override: float | None = None
    next_due_date_override: str | None = None
    category: str | None = None
    icon: str | None = None
    notes: str = ""


@dataclass(slots=True)
class ServiceHistoryRecord:
    service_id: str
    vehicle_id: str
    vehicle_name: str
    task_title: str
    completed_mileage: float | None
    completed_date: str
    created_at: str
    task_id: str | None = None
    cost: float | None = None
    notes: str = ""
    category: str | None = None


@dataclass(slots=True)
class GasPurchaseRecord:
    purchase_id: str
    vehicle_id: str
    vehicle_name: str
    purchase_date: str      # ISO date "YYYY-MM-DD"
    mileage: float | None
    gallons: float | None
    total_cost: float | None
    price_per_gallon: float | None
    notes: str = ""
    created_at: str = ""


class VehicleMaintenanceStore:
    """Persistence for vehicles and tasks."""

    def __init__(self, hass: HomeAssistant) -> None:
        self.hass = hass
        self._store = storage.Store(hass, STORAGE_VERSION, STORAGE_KEY)
        self.vehicles: dict[str, VehicleRecord] = {}
        self.tasks: dict[str, TaskRecord] = {}
        self.service_history: list[ServiceHistoryRecord] = []
        self.gas_purchases: list[GasPurchaseRecord] = []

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
        self.service_history = [
            ServiceHistoryRecord(**item)
            for item in data.get("service_history", [])
        ]
        self.gas_purchases = [
            GasPurchaseRecord(**item)
            for item in data.get("gas_purchases", [])
        ]

    async def async_save(self) -> None:
        await self._store.async_save(
            {
                "vehicles": [asdict(vehicle) for vehicle in self.vehicles.values()],
                "tasks": [asdict(task) for task in self.tasks.values()],
                "service_history": [asdict(record) for record in self.service_history],
                "gas_purchases": [asdict(record) for record in self.gas_purchases],
            }
        )
