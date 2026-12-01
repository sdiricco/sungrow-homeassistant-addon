"""Pubblicazione dei dati in Home Assistant tramite MQTT Discovery."""
import json
import logging
import threading
from typing import Any, Dict, Iterable, Optional

import paho.mqtt.client as mqtt

from . import constants
from .sensors import SensorDef

_LOGGER = logging.getLogger(__name__)


def _new_client() -> mqtt.Client:
    """Crea il client compatibile sia con paho-mqtt 1.x sia 2.x."""
    if hasattr(mqtt, "CallbackAPIVersion"):
        return mqtt.Client(mqtt.CallbackAPIVersion.VERSION1, client_id="sungrow-addon")
    return mqtt.Client(client_id="sungrow-addon")


class MQTTClient:
    """Client MQTT con discovery, stato JSON per dispositivo e disponibilità."""

    def __init__(self, host: str = constants.MQTT_HOST, port: int = constants.MQTT_PORT,
                 username: Optional[str] = None, password: Optional[str] = None):
        self.host = host
        self.port = port
        self._connected = threading.Event()
        self._announced: set = set()
        self.client = _new_client()
        if username:
            self.client.username_pw_set(username, password)
        self.client.will_set(constants.AVAILABILITY_TOPIC, "offline", retain=True)
        self.client.on_connect = self._on_connect
        self.client.on_disconnect = self._on_disconnect

    @property
    def connected(self) -> bool:
        return self._connected.is_set()

    def _on_connect(self, client, userdata, flags, rc):
        if rc == 0:
            _LOGGER.info("Connesso al broker MQTT %s:%s", self.host, self.port)
            self._announced.clear()  # dopo una riconnessione ripubblica la discovery
            client.publish(constants.AVAILABILITY_TOPIC, "online", retain=True)
            self._connected.set()
        else:
            _LOGGER.error("Connessione MQTT rifiutata (codice %s): controlla utente/password", rc)

    def _on_disconnect(self, client, userdata, rc):
        self._connected.clear()
        if rc != 0:
            _LOGGER.warning("Disconnesso dal broker MQTT (codice %s), riconnessione in corso", rc)

    def connect(self, timeout: float = 15) -> bool:
        """Si connette e attende la conferma del broker."""
        try:
            self.client.connect(self.host, self.port, keepalive=60)
        except OSError as err:
            _LOGGER.error("Impossibile raggiungere il broker MQTT %s:%s: %s", self.host, self.port, err)
            return False
        self.client.loop_start()
        return self._connected.wait(timeout)

    def disconnect(self):
        self.client.publish(constants.AVAILABILITY_TOPIC, "offline", retain=True)
        self.client.loop_stop()
        self.client.disconnect()

    # ------------------------------------------------------------- discovery
    @staticmethod
    def state_topic(device_id: str) -> str:
        return f"{constants.BASE_TOPIC}/{device_id}/state"

    @staticmethod
    def discovery_config(device_id: str, sensor: SensorDef, device_info: Dict[str, Any]) -> Dict[str, Any]:
        unique_id = f"sungrow_{device_id}_{sensor.key}"
        config: Dict[str, Any] = {
            "name": sensor.name,
            "unique_id": unique_id,
            "state_topic": MQTTClient.state_topic(device_id),
            "value_template": f"{{{{ value_json.{sensor.key} }}}}",
            "availability_topic": constants.AVAILABILITY_TOPIC,
            "device": device_info,
            "origin": {"name": "Sungrow iSolarCloud add-on"},
        }
        for attr, field in (("device_class", "device_class"), ("unit", "unit_of_measurement"),
                            ("state_class", "state_class"), ("icon", "icon"),
                            ("precision", "suggested_display_precision")):
            value = getattr(sensor, attr)
            if value is not None:
                config[field] = value
        return config

    def publish_device(self, device_id: str, device_info: Dict[str, Any],
                       sensors: Iterable[SensorDef], values: Dict[str, Any]):
        """Annuncia i sensori (una volta per connessione) e pubblica i valori.

        I valori mancanti vengono pubblicati come null: Home Assistant li mostra come
        "sconosciuto" invece di generare errori di template.
        """
        sensors = list(sensors)
        if device_id not in self._announced:
            for sensor in sensors:
                config = self.discovery_config(device_id, sensor, device_info)
                topic = f"{constants.DISCOVERY_PREFIX}/sensor/{config['unique_id']}/config"
                self.client.publish(topic, json.dumps(config), retain=True)
            self._announced.add(device_id)
            _LOGGER.info("Discovery inviata per %s (%d sensori)", device_info.get("name"), len(sensors))
        state = {s.key: values.get(s.key) for s in sensors}
        self.client.publish(self.state_topic(device_id), json.dumps(state), retain=True)
