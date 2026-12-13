from homeassistant.const import Platform

DOMAIN = "vildmarksbad"

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.DATETIME,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TIME,
]

CONF_TEMP = "temperature_sensor"
CONF_OUTDOOR = "outdoor_sensor"
CONF_PRICE = "price_sensor"
CONF_HEATER = "heater_switch"
CONF_PUMP = "pump_switch"
CONF_PUMP_POWER = "pump_power_sensor"
CONF_HEATER_POWER = "heater_power_sensor"
CONF_FLOW = "flow_sensor"
CONF_OVERHEAT = "overheat_sensors"
CONF_LITRES = "litres"
CONF_WATTS = "heater_watts"
CONF_PUMP_MIN_WATTS = "pump_min_watts"

MODE_OFF = "fra"
MODE_PLAN = "kun_plan"
MODE_ACTIVE = "aktiv"
MODES = [MODE_OFF, MODE_PLAN, MODE_ACTIVE]

DAYS = ["mandag", "tirsdag", "onsdag", "torsdag", "fredag", "loerdag", "soendag"]

STATES = [
    "fra", "varmer", "venter", "starter_pumpe", "efterloeb", "cirkulerer",
    "fejl", "sensor_mangler", "max_temperatur", "ville_varme", "ville_vente",
]

MAX_TEMP = 42.0  # her slukker varmen altid

DEFAULT_SETTINGS = {
    "mode": MODE_PLAN,
    "target": 40.0,
    "min_temp": 5.0,
    "duration": 3.0,
    "circulation_hours": 2.0,
    "circulation_minutes": 10.0,
    "boost": False,
    "extra": None,
    "days": {str(i): {"on": False, "time": "19:00"} for i in range(7)},
}
