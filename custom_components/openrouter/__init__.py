"""OpenRouter integration for Home Assistant."""

from __future__ import annotations

from homeassistant.config_entries import ConfigEntry
from homeassistant.core import HomeAssistant
from homeassistant.helpers import device_registry as dr

from .const import CONF_API_KEY, CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL, DOMAIN
from .coordinator import OpenRouterCoordinator

PLATFORMS = ["sensor"]


async def async_setup_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    coordinator = OpenRouterCoordinator(
        hass,
        api_key=entry.data[CONF_API_KEY],
        update_interval=entry.options.get(CONF_UPDATE_INTERVAL, DEFAULT_UPDATE_INTERVAL),
    )
    await coordinator.async_config_entry_first_refresh()
    _remove_deleted_key_devices(hass, entry, coordinator.data["keys"])

    hass.data.setdefault(DOMAIN, {})
    hass.data[DOMAIN][entry.entry_id] = coordinator

    await hass.config_entries.async_forward_entry_setups(entry, PLATFORMS)
    entry.async_on_unload(entry.add_update_listener(_async_update_options))

    return True


async def async_remove_config_entry_device(
    hass: HomeAssistant, entry: ConfigEntry, device: dr.DeviceEntry
) -> bool:
    return _is_key_device(entry, device)


def _is_key_device(entry: ConfigEntry, device: dr.DeviceEntry) -> bool:
    prefix = f"{entry.entry_id}_"
    return any(
        domain == DOMAIN and ident.startswith(prefix)
        for domain, ident in device.identifiers
    )


def _remove_deleted_key_devices(
    hass: HomeAssistant, entry: ConfigEntry, keys: list[dict]
) -> None:
    existing_key_identifiers = {
        (DOMAIN, f"{entry.entry_id}_{key['hash']}") for key in keys
    }
    device_registry = dr.async_get(hass)
    for device in dr.async_entries_for_config_entry(device_registry, entry.entry_id):
        if _is_key_device(entry, device) and not (
            device.identifiers & existing_key_identifiers
        ):
            device_registry.async_update_device(
                device.id, remove_config_entry_id=entry.entry_id
            )


async def async_unload_entry(hass: HomeAssistant, entry: ConfigEntry) -> bool:
    unload_ok = await hass.config_entries.async_unload_platforms(entry, PLATFORMS)
    if unload_ok:
        hass.data[DOMAIN].pop(entry.entry_id)
    return unload_ok


async def _async_update_options(hass: HomeAssistant, entry: ConfigEntry) -> None:
    await hass.config_entries.async_reload(entry.entry_id)
