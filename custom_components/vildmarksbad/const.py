from homeassistant.const import Platform

DOMAIN = "vildmarksbad"

PLATFORMS = [
    Platform.BINARY_SENSOR,
    Platform.BUTTON,
    Platform.DATE,
    Platform.DATETIME,
    Platform.NUMBER,
    Platform.SELECT,
    Platform.SENSOR,
    Platform.SWITCH,
    Platform.TIME,
]

CONF_TEMP = "temperature_sensor"
CONF_OUTDOOR = "outdoor_sensor"
CONF_BOX_TEMP = "box_temperature_sensor"
CONF_RELAY_TEMP = "relay_temperature_sensor"
CONF_WEATHER = "weather_entity"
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
CONF_SECOND_TEMP = "second_temperature_sensor"
CONF_SHELLY_HOST = "shelly_host"
CONF_SHELLY_ID = "shelly_output"
CONF_NOTIFY = "notify_service"
CONF_NOTIFY_READY = "notify_ready"  # hvem der faar "badet er klar"; tom = de samme som ellers
CONF_MEASUREMENTS = "measurements"
CONF_ADDITIONS = "additions"
DEFAULT_ADDITIONS = ["add_chlorine"]
DEFAULT_MEASUREMENTS = ["ph", "chlorine", "alkalinity"]  # det, typiske teststrimler maaler

# Varmerelaeet slukker selv efter saa mange sekunder, hvis ingen fornyer det.
FAILSAFE_SECONDS = 300

MODE_BATHE = "bade"
MODE_PLANNED = "planlaeg"
MODE_ECO = "eco"
MODE_FROST = "frostsikker"
MODE_SMART = "smart"
MODES = [MODE_BATHE, MODE_SMART, MODE_PLANNED, MODE_ECO, MODE_FROST]

BATHING_HOURS = 4.0  # saa laenge holder "Jeg gaar i bad nu" varmen, hvis ingen slaar den fra

FROST_TEMP = 5.0  # vandet maa aldrig blive koldere, uanset tilstand og pris

DAYS = ["mandag", "tirsdag", "onsdag", "torsdag", "fredag", "loerdag", "soendag"]

STATES = [
    "toemt", "varmer", "venter", "starter_pumpe", "efterloeb", "cirkulerer", "frostsikrer",
    "fejl", "sensor_mangler", "max_temperatur", "ville_varme", "ville_vente", "shelly_svarer_ikke", "venter_paa_udstyr",
]

MAX_TEMP = 42.0  # her slukker varmen altid, undtagen under valgt overtemperatur
CONF_OVERTEMP = "overtemperature"  # ejerens valg: gem varme op til saa meget; PLAN_MAX = fra
OVERTEMP_MAX = 45.0
PLAN_MAX = 41.0  # hoejere forvarmer planen aldrig

DEFAULT_SETTINGS = {
    "mode": MODE_PLANNED,
    "trial": True,  # Proevekoersel: ingen relaeer roeres
    "empty": False,
    "max_price": 1.5,
    "target": 40.0,
    "min_temp": 5.0,
    "smart_min": 38.0,  # saa koldt maa badet blive i Smart
    "duration": 3.0,
    "circulation_hours": 2.0,
    "circulation_minutes": 10.0,
    "filter_day": 0.0,
    "filter_week": 0.0,
    "extra": None,
    "water_test_days": 7.0,
    "filter_clean_days": 60.0,
    "filter_clean_baths": 10.0,
    "partial_baths": 15.0,
    "water_change_baths": 60.0,
    "water_change_days": 180.0,
    "cheap_boost": False,  # varm ekstra, naar stroemmen er meget billig
    "cheap_temp": 41.0,
    "overtemp": 45.0,  # dagligt valg; aldrig over det, der er tilladt i opsaetningen
    "relay_warn": 90.0,  # saa varmt maa relaeet blive, foer der sendes besked
    "night_temp": 41.0,  # saa varmt maa der gemmes til om natten; hoejst badetemperaturen = fra
    "vacation": False,  # feriemode: ingen bade og ingen forvarmning, kun frostsikring
    "vacation_from": None,
    "vacation_back": None,  # foerste dag hjemme igen
    "ready_notice": True,  # besked, naar badet er klar
    "ready_sent": None,
    "late_sent": None,
    "lid_ratio": None,  # sidste afkoling i forhold til normalen
    "lid_alarm": False,
    "mix_minutes": 30.0,  # saa laenge blander pumpen, naar der er haeldt noget i
    "mix_until": None,
    "pump_last": None,  # sidst pumpen koerte
    "bathing": None,  # hvornaar der blev trykket "Jeg gaar i bad nu"
    "days": {str(i): {"on": False, "time": "19:00"} for i in range(7)},
}
