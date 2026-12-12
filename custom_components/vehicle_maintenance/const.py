"""Constants for Vehicle Maintenance."""

from __future__ import annotations

from homeassistant.components.button import DOMAIN as BUTTON_DOMAIN
from homeassistant.components.date import DOMAIN as DATE_DOMAIN
from homeassistant.components.binary_sensor import DOMAIN as BINARY_SENSOR_DOMAIN
from homeassistant.components.number import DOMAIN as NUMBER_DOMAIN
from homeassistant.components.select import DOMAIN as SELECT_DOMAIN
from homeassistant.components.sensor import DOMAIN as SENSOR_DOMAIN
from homeassistant.components.text import DOMAIN as TEXT_DOMAIN

DOMAIN = "vehicle_maintenance"
NAME = "Vehicle Maintenance"
VERSION = "0.2.0"
PANEL_URL = "vehicle-maintenance"
PANEL_API_PATH = "/vehicle_maintenance_static"
PANEL_API_URL = f"{PANEL_API_PATH}/main.js?v={VERSION}"
PANEL_TITLE = NAME
PANEL_ICON = "mdi:car-wrench"
PANEL_NAME = "vehicle-maintenance-panel"

PLATFORMS = [
    SENSOR_DOMAIN,
    BINARY_SENSOR_DOMAIN,
    NUMBER_DOMAIN,
    DATE_DOMAIN,
    BUTTON_DOMAIN,
    TEXT_DOMAIN,
    SELECT_DOMAIN,
]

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
ATTR_ODOMETER_STATUS = "odometer_status"
ATTR_ODOMETER_ERROR = "odometer_error"
ATTR_LAST_SERVICE_MILEAGE = "last_service_mileage"
ATTR_MILES_SINCE_SERVICE = "miles_since_service"
ATTR_INTERVAL_MILES = "interval_miles"
ATTR_NEXT_DUE_MILEAGE = "next_due_mileage"
ATTR_NEXT_DUE_MILEAGE_OVERRIDE = "next_due_mileage_override"
ATTR_MILES_REMAINING = "miles_remaining"
ATTR_DAYS_REMAINING = "days_remaining"
ATTR_LAST_SERVICE_DATE = "last_service_date"
ATTR_INTERVAL_MONTHS = "interval_months"
ATTR_INTERVAL_DAYS = "interval_days"
ATTR_NEXT_DUE_DATE = "next_due_date"
ATTR_NEXT_DUE_DATE_OVERRIDE = "next_due_date_override"
ATTR_DUE_REASON = "due_reason"
ATTR_NEXT_DUE_TRIGGER = "next_due_trigger"
ATTR_DUE_SOON_MILES = "due_soon_miles"
ATTR_DUE_SOON_DAYS = "due_soon_days"
ATTR_IS_DUE_SOON = "is_due_soon"
ATTR_IS_DUE_SOON_BY_MILEAGE = "is_due_soon_by_mileage"
ATTR_IS_DUE_SOON_BY_DATE = "is_due_soon_by_date"
ATTR_NOTES = "notes"
ATTR_SERVICE_COST = "service_cost"
ATTR_TASK_CATEGORY = "task_category"
ATTR_SERVICE_HISTORY = "service_history"
ATTR_SERVICE_HISTORY_COUNT = "service_history_count"

TASK_CATEGORIES = [
    "general",
    "fluids",
    "filters",
    "tires",
    "ignition",
    "inspection",
    "brakes",
    "battery",
]

TASK_CATEGORY_LABELS = {
    "general": "General",
    "fluids": "Fluids",
    "filters": "Filters",
    "tires": "Tires",
    "ignition": "Ignition",
    "inspection": "Inspection",
    "brakes": "Brakes",
    "battery": "Battery",
}

TASK_CATEGORY_ICONS = {
    "general": "mdi:wrench",
    "fluids": "mdi:oil",
    "filters": "mdi:air-filter",
    "tires": "mdi:tire",
    "ignition": "mdi:flash",
    "inspection": "mdi:clipboard-check-outline",
    "brakes": "mdi:car-brake-alert",
    "battery": "mdi:car-battery",
}

SERVICE_ADD_VEHICLE = "add_vehicle"
SERVICE_DELETE_VEHICLE = "delete_vehicle"
SERVICE_ADD_TASK = "add_task"
SERVICE_UPDATE_TASK = "update_task"
SERVICE_SET_ODOMETER = "set_odometer"
SERVICE_MARK_TASK_COMPLETED = "mark_task_completed"
SERVICE_DELETE_TASK = "delete_task"
SERVICE_UPDATE_SERVICE_HISTORY = "update_service_history"
SERVICE_ADD_GAS_PURCHASE = "add_gas_purchase"
SERVICE_UPDATE_GAS_PURCHASE = "update_gas_purchase"
SERVICE_DELETE_GAS_PURCHASE = "delete_gas_purchase"

DEFAULT_DUE_SOON_DAYS = 30
