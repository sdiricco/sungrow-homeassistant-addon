"""Configurazione dell'integrazione, letta dalle variabili d'ambiente."""
import os

# iSolarCloud OpenAPI (server europeo)
API_BASE_URL = os.getenv("API_BASE_URL", "https://gateway.isolarcloud.eu/openapi")
API_LANG = "_en_US"  # senza questo l'API risponde con unità e nomi in cinese
API_SYS_CODE = "901"
API_TIMEOUT = 30

APP_KEY = os.getenv("APP_KEY", "")
API_ACCESS_KEY = os.getenv("API_ACCESS_KEY", "")
USER_ACCOUNT = os.getenv("USER_ACCOUNT", "")
USER_PASSWORD = os.getenv("USER_PASSWORD", "")

# Intervallo di aggiornamento in secondi (iSolarCloud aggiorna i dati ogni 5 minuti)
SCAN_INTERVAL = int(os.getenv("SCAN_INTERVAL", "300"))
# Ogni quanto rileggere l'elenco impianti/dispositivi
DEVICE_REFRESH_INTERVAL = 3600

# MQTT (dentro Home Assistant arrivano dal servizio del broker Mosquitto)
MQTT_HOST = os.getenv("MQTT_HOST", "core-mosquitto")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
MQTT_USER = os.getenv("MQTT_USER") or None
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD") or None

DISCOVERY_PREFIX = "homeassistant"
BASE_TOPIC = "sungrow"
AVAILABILITY_TOPIC = f"{BASE_TOPIC}/status"

DOMAIN = "sungrow"
