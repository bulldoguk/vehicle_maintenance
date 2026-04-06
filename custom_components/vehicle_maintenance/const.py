"""Constants for Vehicle Maintenance."""

from __future__ import annotations

from homeassistant.components.binary_sensor import DOMAIN as BINARY_SENSOR_DOMAIN
from homeassistant.components.sensor import DOMAIN as SENSOR_DOMAIN

DOMAIN = "vehicle_maintenance"
NAME = "Vehicle Maintenance"
VERSION = "0.1.0"

PLATFORMS = [SENSOR_DOMAIN, BINARY_SENSOR_DOMAIN]

STORAGE_KEY = f"{DOMAIN}.storage"
STORAGE_VERSION = 1

SOURCE_ENTITY = "entity"
SOURCE_MANUAL = "manual"
ODOMETER_SOURCES = [SOURCE_ENTITY, SOURCE_MANUAL]

ATTR_VEHICLE_ID = "vehicle_id"
ATTR_VEHICLE_NAME = "vehicle_name"
ATTR_SOURCE_TYPE = "source_type"
ATTR_SOURCE_ENTITY = "source_entity"
ATTR_CURRENT_MILEAGE = "current_mileage"
ATTR_LAST_SERVICE_MILEAGE = "last_service_mileage"
ATTR_MILES_SINCE_SERVICE = "miles_since_service"
ATTR_INTERVAL_MILES = "interval_miles"
ATTR_NEXT_DUE_MILEAGE = "next_due_mileage"
ATTR_MILES_REMAINING = "miles_remaining"
ATTR_LAST_SERVICE_DATE = "last_service_date"
ATTR_INTERVAL_MONTHS = "interval_months"
ATTR_NEXT_DUE_DATE = "next_due_date"
ATTR_DUE_REASON = "due_reason"
ATTR_DUE_SOON_MILES = "due_soon_miles"
ATTR_IS_DUE_SOON = "is_due_soon"
ATTR_NOTES = "notes"

SERVICE_ADD_VEHICLE = "add_vehicle"
SERVICE_ADD_TASK = "add_task"
SERVICE_SET_ODOMETER = "set_odometer"
SERVICE_MARK_TASK_COMPLETED = "mark_task_completed"
