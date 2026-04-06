# Vehicle Maintenance MVP

Purpose: add mileage-based vehicle maintenance tracking to Home Assistant without forcing that logic into the date-based `home_maintenance` integration.

## Recommendation

Build a new local custom integration:

- domain: `vehicle_maintenance`
- location: `custom_components/vehicle_maintenance/`

Do not fork `home_maintenance` for the MVP.

Reason:

- `home_maintenance` is date-based at its core
- vehicle maintenance needs a different task model
- some vehicles will use HA odometer entities, others will be manual-only
- a small purpose-built integration will be easier to maintain than a fork

## Core Model

Split the data model into two layers:

1. vehicles
2. maintenance tasks

### Vehicle record

Each vehicle should have:

- `vehicle_id`
- `name`
- `odometer_source_type`
  - `entity`
  - `manual`
- `odometer_entity`
  - used when `odometer_source_type == entity`
- `manual_odometer`
  - used when `odometer_source_type == manual`
- `due_soon_miles`
  - vehicle-level default threshold for advance notice
- `unit`
  - default `mi`
- `notes`
  - optional

Examples:

- `silverado`
  - name: `Silverado 2500HD`
  - source: `entity`
  - odometer entity: `sensor.2026_chevrolet_silverado_2500hd_odo_read_mi`

- `traverse`
  - name: `Traverse`
  - source: `entity`
  - odometer entity: `sensor.2023_chevrolet_traverse_odometer`
  - exact entity name to confirm during implementation

- `manual_vehicle_1`
  - name: `Trailer`
  - source: `manual`
  - manual odometer: `12450`

Initial default:

- `due_soon_miles: 250`

This should be configurable per vehicle so real-world usage can be tuned later.

### Maintenance task record

Each task should have:

- `task_id`
- `vehicle_id`
- `title`
- `interval_miles`
- `last_service_mileage`
- `last_service_date`
  - optional but recommended
- `interval_months`
  - optional
- `icon`
  - optional
- `notes`
  - optional

Examples:

- `silverado_oil_change`
  - vehicle: `silverado`
  - title: `Oil Change`
  - interval_miles: `5000`
  - interval_months: `12`

- `silverado_tire_rotation`
  - vehicle: `silverado`
  - title: `Tire Rotation`
  - interval_miles: `7500`

## Due Logic

Each task should calculate:

- `current_mileage`
- `miles_since_service`
- `next_due_mileage`
- `miles_remaining`
- `next_due_date`
  - if `interval_months` is set
- `due_reason`
  - `mileage`
  - `date`
  - `both`
  - `none`

### Binary due state

Task binary sensor is `on` when:

- `current_mileage >= next_due_mileage`
  - or
- `today >= next_due_date`

If both apply, `due_reason = both`.

### Due-soon behavior

Optional future enhancement:

- expose a separate `due_soon` attribute or sensor
- true when `miles_remaining <= vehicle.due_soon_miles`

For MVP, an attribute is enough.

## Entities

### Vehicle entities

For each vehicle:

- sensor: current mileage

Suggested entity pattern:

- `sensor.vehicle_maintenance_<vehicle_id>_odometer`

Attributes:

- `vehicle_id`
- `source_type`
- `source_entity`
- `last_updated`

### Task entities

For each maintenance task:

- binary sensor: due now

Suggested entity pattern:

- `binary_sensor.vehicle_maintenance_<vehicle_id>_<task_slug>`

Attributes:

- `vehicle_id`
- `vehicle_name`
- `current_mileage`
- `last_service_mileage`
- `miles_since_service`
- `interval_miles`
- `next_due_mileage`
- `miles_remaining`
- `last_service_date`
- `interval_months`
- `next_due_date`
- `due_reason`
- `due_soon_miles`
- `is_due_soon`
- `notes`

Optional later:

- sensor for `miles_remaining`
- sensor for `next_due_mileage`

For MVP, attributes on the binary sensor are probably enough.

## Services

### `vehicle_maintenance.set_odometer`

Purpose:

- update a manual vehicle’s odometer

Fields:

- `vehicle_id`
- `odometer`

### `vehicle_maintenance.add_mileage`

Purpose:

- increment a manual vehicle’s odometer by a delta

Fields:

- `vehicle_id`
- `miles`

### `vehicle_maintenance.mark_task_completed`

Purpose:

- mark a maintenance task as completed using current mileage or an override

Fields:

- `entity_id` or `task_id`
- `completed_mileage`
  - optional, default current vehicle mileage
- `completed_date`
  - optional, default today

Effect:

- updates `last_service_mileage`
- updates `last_service_date`
- recalculates due state

## Storage

Store vehicles and tasks in integration-managed storage, not YAML.

Suggested storage structure:

```json
{
  "vehicles": [
    {
      "vehicle_id": "silverado",
      "name": "Silverado 2500HD",
      "odometer_source_type": "entity",
      "odometer_entity": "sensor.2026_chevrolet_silverado_2500hd_odo_read_mi",
      "manual_odometer": null,
      "due_soon_miles": 250,
      "unit": "mi",
      "notes": ""
    }
  ],
  "tasks": [
    {
      "task_id": "silverado_oil_change",
      "vehicle_id": "silverado",
      "title": "Oil Change",
      "interval_miles": 5000,
      "interval_months": 12,
      "last_service_mileage": 12000,
      "last_service_date": "2026-04-01",
      "icon": "mdi:oil",
      "notes": ""
    }
  ]
}
```

## Config Flow / UI Scope

MVP UI should stay minimal.

Recommended MVP:

- config entry setup only
- add/edit vehicles and tasks through services first
- optional Lovelace view based on exposed entities

Second phase:

- config flow options or custom panel for managing vehicles/tasks

This keeps the first version small and reliable.

## File Layout

Suggested file layout:

```text
custom_components/vehicle_maintenance/
  __init__.py
  manifest.json
  const.py
  storage.py
  coordinator.py
  sensor.py
  binary_sensor.py
  services.py
  services.yaml
  config_flow.py
  translations/en.json
```

### File responsibilities

- `__init__.py`
  - setup entry
  - register services
  - initialize storage/coordinator

- `manifest.json`
  - integration metadata

- `const.py`
  - domain, storage keys, attribute names

- `storage.py`
  - vehicle/task dataclasses
  - load/save storage

- `coordinator.py`
  - resolve live odometer values
  - recalculate derived task state

- `sensor.py`
  - vehicle mileage sensors

- `binary_sensor.py`
  - maintenance task due sensors

- `services.py`
  - service handlers for odometer updates and task completion

- `services.yaml`
  - service descriptions for HA UI

- `config_flow.py`
  - minimal setup entry
  - optional later enhancement for UI management

## Dashboard / UX Direction

Best fit with the current repo:

- add a vehicle maintenance section or subview to `dashboards/tablet.yaml`
- show due tasks with attributes like:
  - `Oil Change`
  - `Silverado 2500HD`
  - `312 miles remaining`

For manual vehicles:

- use recurring to-do reminders to update mileage
- those reminders are complementary, not a substitute for the integration

## MVP Rollout Plan

1. Build integration skeleton and storage
2. Add one entity-backed vehicle
   - Silverado
3. Add one manual vehicle
4. Add two tasks
   - oil change
   - tire rotation
5. Implement `mark_task_completed`
6. Add a simple dashboard view
7. Expand to all vehicles

## Open Questions

- Confirm the Traverse odometer entity ID
- Decided: manual vehicles will support direct `set_odometer`
- Decided: `interval_months` is part of MVP
- Decided: due-soon starts as an attribute using a vehicle-level `due_soon_miles` default of `250`
