"""Number entities for Vehicle Maintenance."""

from __future__ import annotations

from homeassistant.components.number import NumberEntity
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
    """Set up number entities."""
    manager: VehicleMaintenanceManager = hass.data[DOMAIN][entry.entry_id]
    manager.add_number_entities = async_add_entities

    entities: list[NumberEntity] = []
    form_entities = [
        NewVehicleManualOdometerNumber(manager),
        NewVehicleDueSoonMilesNumber(manager),
        NewTaskIntervalMilesNumber(manager),
        NewTaskIntervalMonthsNumber(manager),
        NewTaskIntervalDaysNumber(manager),
        NewTaskDueSoonMilesNumber(manager),
        NewTaskLastServiceMileageNumber(manager),
    ]
    manager.form_entities.extend(form_entities)
    entities.extend(form_entities)
    for vehicle in manager.get_vehicle_records():
        if vehicle.odometer_source_type == "manual":
            vehicle_entities = [VehicleManualOdometerNumber(manager, vehicle.vehicle_id)]
            manager.vehicle_number_entities[vehicle.vehicle_id] = vehicle_entities
            entities.extend(vehicle_entities)
    for task in manager.get_task_records():
        task_entities = [
            TaskIntervalMilesNumber(manager, task.task_id),
            TaskIntervalMonthsNumber(manager, task.task_id),
            TaskIntervalDaysNumber(manager, task.task_id),
            TaskDueSoonMilesNumber(manager, task.task_id),
            TaskLastServiceMileageNumber(manager, task.task_id),
            TaskNextDueMileageOverrideNumber(manager, task.task_id),
            TaskCompletionMileageNumber(manager, task.task_id),
        ]
        manager.task_number_entities[task.task_id] = task_entities
        entities.extend(task_entities)

    async_add_entities(entities)


class TaskNumberEntity(NumberEntity):
    """Base class for task-backed number entities."""

    _attr_mode = "box"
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


class VehicleNumberEntity(NumberEntity):
    """Base class for vehicle-backed number entities."""

    _attr_mode = "box"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, manager: VehicleMaintenanceManager, vehicle_id: str) -> None:
        self.manager = manager
        self.vehicle_id = vehicle_id

    @property
    def available(self) -> bool:
        return self.manager.get_vehicle(self.vehicle_id) is not None

    def _vehicle_name(self) -> str:
        vehicle = self.manager.get_vehicle(self.vehicle_id)
        return self.vehicle_id if vehicle is None else vehicle.name

    @property
    def extra_state_attributes(self) -> dict:
        vehicle = self.manager.get_vehicle(self.vehicle_id)
        return (
            {}
            if vehicle is None
            else {
                "vehicle_id": vehicle.vehicle_id,
                "vehicle_name": vehicle.name,
                "flow": "vehicle_editor",
                "editor_field": "manual_odometer",
            }
        )


class FormNumberEntity(NumberEntity):
    """Base class for dashboard form number entities."""

    _attr_mode = "box"
    _attr_entity_category = EntityCategory.CONFIG

    def __init__(self, manager: VehicleMaintenanceManager) -> None:
        self.manager = manager


class NewVehicleManualOdometerNumber(FormNumberEntity):
    _attr_native_min_value = 0
    _attr_native_step = 1
    _attr_native_max_value = 999999
    _attr_icon = "mdi:speedometer"

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_new_vehicle_manual_odometer"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance New Vehicle Manual Odometer"

    @property
    def native_value(self) -> float:
        return self.manager.new_vehicle_manual_odometer

    async def async_set_native_value(self, value: float) -> None:
        await self.manager.async_set_new_vehicle_manual_odometer(value)


class VehicleManualOdometerNumber(VehicleNumberEntity):
    """Editable odometer for manual vehicles."""

    _attr_native_min_value = 0
    _attr_native_step = 1
    _attr_native_max_value = 999999
    _attr_icon = "mdi:speedometer"

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.vehicle_id}_manual_odometer"

    @property
    def name(self) -> str:
        return f"{self._vehicle_name()} Odometer"

    @property
    def native_value(self) -> float:
        vehicle = self.manager.get_vehicle(self.vehicle_id)
        return 0 if vehicle is None or vehicle.manual_odometer is None else vehicle.manual_odometer

    async def async_set_native_value(self, value: float) -> None:
        await self.manager.async_set_manual_odometer(self.vehicle_id, float(value))


class NewVehicleDueSoonMilesNumber(FormNumberEntity):
    _attr_native_min_value = 0
    _attr_native_step = 10
    _attr_native_max_value = 5000
    _attr_icon = "mdi:map-marker-distance"

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_new_vehicle_due_soon_miles"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance New Vehicle Due Soon Miles"

    @property
    def native_value(self) -> float:
        return self.manager.new_vehicle_due_soon_miles

    async def async_set_native_value(self, value: float) -> None:
        await self.manager.async_set_new_vehicle_due_soon_miles(value)


class NewTaskIntervalMilesNumber(FormNumberEntity):
    _attr_native_min_value = 0
    _attr_native_step = 500
    _attr_native_max_value = 250000
    _attr_icon = "mdi:counter"

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_new_task_interval_miles"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance New Task Interval Miles"

    @property
    def native_value(self) -> float:
        return self.manager.new_task_interval_miles

    async def async_set_native_value(self, value: float) -> None:
        await self.manager.async_set_new_task_interval_miles(value)


class NewTaskIntervalMonthsNumber(FormNumberEntity):
    _attr_native_min_value = 0
    _attr_native_step = 1
    _attr_native_max_value = 240
    _attr_icon = "mdi:calendar-month"

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_new_task_interval_months"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance New Task Interval Months"

    @property
    def native_value(self) -> float:
        return self.manager.new_task_interval_months

    async def async_set_native_value(self, value: float) -> None:
        await self.manager.async_set_new_task_interval_months(value)


class NewTaskIntervalDaysNumber(FormNumberEntity):
    _attr_native_min_value = 0
    _attr_native_step = 1
    _attr_native_max_value = 3650
    _attr_icon = "mdi:calendar-range"

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_new_task_interval_days"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance New Task Interval Days"

    @property
    def native_value(self) -> float:
        return self.manager.new_task_interval_days

    async def async_set_native_value(self, value: float) -> None:
        await self.manager.async_set_new_task_interval_days(value)


class NewTaskDueSoonMilesNumber(FormNumberEntity):
    _attr_native_min_value = 0
    _attr_native_step = 10
    _attr_native_max_value = 5000
    _attr_icon = "mdi:map-marker-distance"

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_new_task_due_soon_miles"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance New Task Due Soon Miles"

    @property
    def native_value(self) -> float:
        return self.manager.new_task_due_soon_miles

    async def async_set_native_value(self, value: float) -> None:
        await self.manager.async_set_new_task_due_soon_miles(value)


class NewTaskLastServiceMileageNumber(FormNumberEntity):
    _attr_native_min_value = 0
    _attr_native_step = 1
    _attr_native_max_value = 999999
    _attr_icon = "mdi:road-variant"

    @property
    def unique_id(self) -> str:
        return "vehicle_maintenance_new_task_last_service_mileage"

    @property
    def name(self) -> str:
        return "Vehicle Maintenance New Task Last Service Mileage"

    @property
    def native_value(self) -> float:
        return self.manager.new_task_last_service_mileage

    async def async_set_native_value(self, value: float) -> None:
        await self.manager.async_set_new_task_last_service_mileage(value)


class TaskIntervalMilesNumber(TaskNumberEntity):
    """Editable mileage interval."""

    _attr_native_min_value = 0
    _attr_native_step = 500
    _attr_native_max_value = 250000
    _attr_icon = "mdi:counter"

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.task_id}_interval_miles"

    @property
    def name(self) -> str:
        return f"{self._task_name()} Interval Miles"

    @property
    def native_value(self) -> float | None:
        task = self.manager.get_task(self.task_id)
        return None if task is None else task.interval_miles

    @property
    def extra_state_attributes(self) -> dict:
        attrs = super().extra_state_attributes
        attrs["editor_field"] = "interval_miles"
        return attrs

    async def async_set_native_value(self, value: float) -> None:
        interval = int(value)
        await self.manager.async_update_task(
            self.task_id,
            {"interval_miles": None if interval == 0 else interval},
        )


class TaskIntervalMonthsNumber(TaskNumberEntity):
    """Editable time interval."""

    _attr_native_min_value = 0
    _attr_native_step = 1
    _attr_native_max_value = 240
    _attr_icon = "mdi:calendar-month"

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.task_id}_interval_months"

    @property
    def name(self) -> str:
        return f"{self._task_name()} Interval Months"

    @property
    def native_value(self) -> float | None:
        task = self.manager.get_task(self.task_id)
        return None if task is None else task.interval_months

    @property
    def extra_state_attributes(self) -> dict:
        attrs = super().extra_state_attributes
        attrs["editor_field"] = "interval_months"
        return attrs

    async def async_set_native_value(self, value: float) -> None:
        interval = int(value)
        await self.manager.async_update_task(
            self.task_id,
            {"interval_months": None if interval == 0 else interval},
        )


class TaskIntervalDaysNumber(TaskNumberEntity):
    """Editable day-based time interval."""

    _attr_native_min_value = 0
    _attr_native_step = 1
    _attr_native_max_value = 3650
    _attr_icon = "mdi:calendar-range"

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.task_id}_interval_days"

    @property
    def name(self) -> str:
        return f"{self._task_name()} Interval Days"

    @property
    def native_value(self) -> float | None:
        task = self.manager.get_task(self.task_id)
        return None if task is None else task.interval_days

    @property
    def extra_state_attributes(self) -> dict:
        attrs = super().extra_state_attributes
        attrs["editor_field"] = "interval_days"
        return attrs

    async def async_set_native_value(self, value: float) -> None:
        interval = int(value)
        await self.manager.async_update_task(
            self.task_id,
            {"interval_days": None if interval == 0 else interval},
        )


class TaskLastServiceMileageNumber(TaskNumberEntity):
    """Editable last-service mileage."""

    _attr_native_min_value = 0
    _attr_native_step = 1
    _attr_native_max_value = 999999
    _attr_icon = "mdi:road-variant"

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.task_id}_last_service_mileage"

    @property
    def name(self) -> str:
        return f"{self._task_name()} Last Service Mileage"

    @property
    def native_value(self) -> float | None:
        task = self.manager.get_task(self.task_id)
        return None if task is None else task.last_service_mileage

    @property
    def extra_state_attributes(self) -> dict:
        attrs = super().extra_state_attributes
        attrs["editor_field"] = "last_service_mileage"
        return attrs

    async def async_set_native_value(self, value: float) -> None:
        await self.manager.async_update_task(
            self.task_id,
            {"last_service_mileage": float(value)},
        )


class TaskDueSoonMilesNumber(TaskNumberEntity):
    """Optional due-soon threshold for this task."""

    _attr_native_min_value = 0
    _attr_native_step = 10
    _attr_native_max_value = 5000
    _attr_icon = "mdi:map-marker-distance"

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.task_id}_due_soon_miles"

    @property
    def name(self) -> str:
        return f"{self._task_name()} Due Soon Miles"

    @property
    def available(self) -> bool:
        task = self.manager.get_task(self.task_id)
        return task is not None and task.interval_miles is not None

    @property
    def native_value(self) -> float | None:
        task = self.manager.get_task(self.task_id)
        return None if task is None else task.due_soon_miles

    @property
    def extra_state_attributes(self) -> dict:
        attrs = super().extra_state_attributes
        attrs["editor_field"] = "due_soon_miles"
        attrs["fallback_field"] = "vehicle_due_soon_miles"
        return attrs

    async def async_set_native_value(self, value: float) -> None:
        due_soon_miles = int(value)
        await self.manager.async_update_task(
            self.task_id,
            {"due_soon_miles": None if due_soon_miles == 0 else due_soon_miles},
        )


class TaskCompletionMileageNumber(TaskNumberEntity):
    """Draft completion mileage used by the confirmation flow."""

    _attr_native_min_value = 0
    _attr_native_step = 1
    _attr_native_max_value = 999999
    _attr_icon = "mdi:road"

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.task_id}_completion_mileage"

    @property
    def name(self) -> str:
        return f"{self._task_name()} Completion Mileage"

    @property
    def extra_state_attributes(self) -> dict:
        attrs = super().extra_state_attributes
        attrs["flow"] = "completion_confirmation"
        task = self.manager.get_task(self.task_id)
        attrs["current_mileage"] = (
            None if task is None else self.manager.get_current_mileage(task.vehicle_id)
        )
        return attrs

    @property
    def native_value(self) -> float | None:
        return self.manager.get_completion_mileage(self.task_id)

    async def async_set_native_value(self, value: float) -> None:
        await self.manager.async_set_completion_mileage(self.task_id, value)


class TaskNextDueMileageOverrideNumber(TaskNumberEntity):
    """Optional one-time next due mileage override."""

    _attr_native_min_value = 0
    _attr_native_step = 1
    _attr_native_max_value = 999999
    _attr_icon = "mdi:map-marker-path"

    @property
    def unique_id(self) -> str:
        return f"vehicle_maintenance_{self.task_id}_next_due_mileage_override"

    @property
    def name(self) -> str:
        return f"{self._task_name()} Next Due Mileage Override"

    @property
    def available(self) -> bool:
        task = self.manager.get_task(self.task_id)
        return task is not None and task.interval_miles is not None

    @property
    def native_value(self) -> float | None:
        task = self.manager.get_task(self.task_id)
        return None if task is None else task.next_due_mileage_override

    @property
    def extra_state_attributes(self) -> dict:
        attrs = super().extra_state_attributes
        attrs["editor_field"] = "next_due_mileage_override"
        attrs["override_scope"] = "next_service_only"
        return attrs

    async def async_set_native_value(self, value: float) -> None:
        override = float(value)
        await self.manager.async_update_task(
            self.task_id,
            {"next_due_mileage_override": None if override == 0 else override},
        )
