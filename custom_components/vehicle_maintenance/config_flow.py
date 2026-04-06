"""Config flow for Vehicle Maintenance."""

from __future__ import annotations

from typing import Any

from homeassistant.config_entries import CONN_CLASS_LOCAL_POLL, ConfigFlow, ConfigFlowResult
import voluptuous as vol

from .const import DOMAIN, NAME


class VehicleMaintenanceConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle a config flow for Vehicle Maintenance."""

    VERSION = 1
    CONNECTION_CLASS = CONN_CLASS_LOCAL_POLL

    async def async_step_user(
        self, user_input: dict[str, Any] | None = None
    ) -> ConfigFlowResult:
        if self._async_current_entries():
            return self.async_abort(reason="single_instance_allowed")

        if user_input is not None:
            return self.async_create_entry(title=NAME, data={})

        return self.async_show_form(step_id="user", data_schema=vol.Schema({}))
