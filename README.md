# Vehicle Maintenance

[![Validate](https://github.com/bulldoguk/vehicle_maintenance/actions/workflows/validate.yml/badge.svg)](https://github.com/bulldoguk/vehicle_maintenance/actions/workflows/validate.yml)

`vehicle_maintenance` is a Home Assistant custom integration for mileage-based vehicle maintenance tracking.

It is designed for setups where some vehicles already expose odometer entities in Home Assistant and others need manual odometer updates.

## Current MVP

The initial version supports:

- vehicle records backed by either a Home Assistant odometer entity or a manual odometer value
- maintenance tasks with mileage intervals
- optional month-based intervals for rules like "5000 miles or 12 months"
- a vehicle-level `due_soon_miles` threshold
- binary sensors for maintenance tasks
- services to add vehicles, add tasks, set a manual odometer, and mark a task completed

## Installation

### HACS

1. Add this repository as a custom repository in HACS.
2. Repository type: `Integration`
3. Install `Vehicle Maintenance`.
4. Restart Home Assistant.
5. Add the integration from Settings > Devices & Services.

### Manual

1. Copy `custom_components/vehicle_maintenance` into your Home Assistant `custom_components` directory.
2. Restart Home Assistant.
3. Add the integration from Settings > Devices & Services.

## Quick Start

Add a vehicle:

```yaml
service: vehicle_maintenance.add_vehicle
data:
  vehicle_id: silverado
  name: Silverado 2500HD
  odometer_source_type: entity
  odometer_entity: sensor.2026_chevrolet_silverado_2500hd_odo_read_mi
  due_soon_miles: 250
```

Add an oil change task:

```yaml
service: vehicle_maintenance.add_task
data:
  vehicle_id: silverado
  title: Oil Change
  interval_miles: 5000
  interval_months: 12
  icon: mdi:oil
```

Add a tire rotation task:

```yaml
service: vehicle_maintenance.add_task
data:
  vehicle_id: silverado
  title: Tire Rotation
  interval_miles: 7500
  icon: mdi:tire
```

Mark a task completed:

```yaml
service: vehicle_maintenance.mark_task_completed
data:
  task_id: silverado_oil_change
```

Set a manual odometer:

```yaml
service: vehicle_maintenance.set_odometer
data:
  vehicle_id: trailer
  odometer: 12450
```

## Entity Model

Each vehicle creates an odometer sensor:

- `sensor.vehicle_maintenance_<vehicle_id>_odometer`

Each maintenance task creates a binary sensor:

- `binary_sensor.vehicle_maintenance_<vehicle_id>_<task_slug>`

Task entities expose attributes including:

- current mileage
- miles since service
- next due mileage
- miles remaining
- last service date
- next due date
- due reason
- due soon threshold

## Scope

This repository is intentionally small and focused on vehicle maintenance. It is not a fork of `home_maintenance`.

## Status

This is an MVP. The integration is usable, but the API and storage model may still evolve.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the initial design notes.
