"""Fælles dashboard for Advanced-integrationerne.

Filen er ens i alle integrationerne, ligesom frontend/advanced-dashboard.js. Den første, der er sat op,
opretter dashboardet, og fanerne findes ud fra, hvad der er installeret. Ret alle kopier samtidig,
og hæv DASHBOARD_VERSION, når javascriptet ændres: den nyeste kopi vises.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from homeassistant.components import frontend
from homeassistant.components.http import StaticPathConfig
from homeassistant.components.lovelace.const import LOVELACE_DATA
from homeassistant.components.lovelace.dashboard import LovelaceStorage
from homeassistant.core import HomeAssistant, callback

DASHBOARD_VERSION = 1
DOMAINS = ("advanced_house_control", "advanced_room_control", "advanced_person", "vildmarksbad")
URL_PATH = "advanced-dashboard"
TITLE = "Advanced"
ICON = "mdi:home-automation"
SCRIPT = "advanced-dashboard.js"
DATA_SCRIPT = "advanced_dashboard_script"


class AdvancedDashboard(LovelaceStorage):
    """Bygger sig selv, til nogen redigerer det. Slettes ændringerne, bygger det sig selv igen."""

    async def _load(self) -> dict[str, Any]:
        data = await super()._load()
        if data["config"] is None:
            data["config"] = {"strategy": {"type": "custom:advanced"}}
        return data


async def async_setup_frontend(hass: HomeAssistant, domain: str) -> None:
    """Kaldes fra async_setup: gør javascriptet til fanerne tilgængeligt."""
    path = Path(__file__).parent / "frontend" / SCRIPT
    url = f"/{domain}/{SCRIPT}"
    await hass.http.async_register_static_paths([StaticPathConfig(url, str(path), True)])
    used = hass.data.get(DATA_SCRIPT)
    if used and used[0] >= DASHBOARD_VERSION:
        return
    if used:
        frontend.remove_extra_js_url(hass, used[1])
    url = f"{url}?v={DASHBOARD_VERSION}"
    hass.data[DATA_SCRIPT] = (DASHBOARD_VERSION, url)
    frontend.add_extra_js_url(hass, url)


@callback
def async_show_dashboard(hass: HomeAssistant) -> None:
    """Kaldes fra async_setup_entry: læg dashboardet i menuen, hvis det ikke er der."""
    dashboards = hass.data[LOVELACE_DATA].dashboards
    if URL_PATH in dashboards or frontend.async_panel_exists(hass, URL_PATH):
        return
    dashboards[URL_PATH] = AdvancedDashboard(
        hass,
        {
            "id": "advanced_dashboard", "url_path": URL_PATH, "title": TITLE, "icon": ICON,
            "require_admin": False, "show_in_sidebar": True,
        },
    )
    frontend.async_register_built_in_panel(
        hass, "lovelace", sidebar_title=TITLE, sidebar_icon=ICON, frontend_url_path=URL_PATH,
        config={"mode": "storage"},
    )


@callback
def async_hide_dashboard(hass: HomeAssistant, entry_id: str) -> None:
    """Kaldes fra async_remove_entry: fjern dashboardet med den sidste integration."""
    if any(e.entry_id != entry_id for d in DOMAINS for e in hass.config_entries.async_entries(d)):
        return
    dashboards = hass.data[LOVELACE_DATA].dashboards
    if isinstance(dashboards.get(URL_PATH), LovelaceStorage) and type(dashboards[URL_PATH]).__name__ == "AdvancedDashboard":
        del dashboards[URL_PATH]
        frontend.async_remove_panel(hass, URL_PATH)
