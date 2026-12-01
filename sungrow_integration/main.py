"""Punto di ingresso: legge iSolarCloud e pubblica i dati in Home Assistant via MQTT."""
import logging
import signal
import sys
import time
from collections import defaultdict
from typing import Any, Dict, List

import requests

from . import constants
from .api_client import SungrowAPIClient, SungrowAPIError
from .mqtt_client import MQTTClient
from .sensors import (DERIVED_SENSORS, DEVICE_SENSORS, DEVICE_TYPE_MODEL, STATION_SENSORS,
                      derived_values, station_values)

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
_LOGGER = logging.getLogger("sungrow")


class SungrowIntegration:
    def __init__(self, api: SungrowAPIClient, mqtt: MQTTClient):
        self.api = api
        self.mqtt = mqtt
        self.stations: List[Dict[str, Any]] = []
        self.devices: List[Dict[str, Any]] = []  # solo i tipi che sappiamo leggere
        self._last_device_refresh = 0.0
        self._running = True

    # ------------------------------------------------------------- dati
    def refresh_devices(self):
        """Rilegge impianti e dispositivi (all'avvio e poi ogni ora)."""
        self.stations = self.api.get_power_station_list()
        devices = []
        for station in self.stations:
            for device in self.api.get_device_list(station["ps_id"]):
                if device.get("device_type") in DEVICE_SENSORS and device.get("ps_key"):
                    device["_ps_id"] = station["ps_id"]
                    devices.append(device)
        self.devices = devices
        self._last_device_refresh = time.monotonic()
        _LOGGER.info("Trovati %d impianti e %d dispositivi supportati: %s", len(self.stations),
                     len(devices), ", ".join(f"{d.get('device_name')} ({d.get('device_model_code')})"
                                             for d in devices))

    @staticmethod
    def station_info(station: Dict[str, Any]) -> Dict[str, Any]:
        return {
            "identifiers": [f"sungrow_ps_{station['ps_id']}"],
            "name": f"Impianto {station.get('ps_name') or station['ps_id']}",
            "manufacturer": "Sungrow",
            "model": "Impianto iSolarCloud",
        }

    @staticmethod
    def device_info(device: Dict[str, Any]) -> Dict[str, Any]:
        model = device.get("device_model_code") or DEVICE_TYPE_MODEL.get(device["device_type"])
        info = {
            "identifiers": [f"sungrow_{device['ps_key']}"],
            "name": f"Sungrow {model}",
            "manufacturer": "Sungrow",
            "model": model,
            "via_device": f"sungrow_ps_{device['_ps_id']}",
        }
        if device.get("device_sn"):
            info["serial_number"] = device["device_sn"]
        return info

    def update(self):
        """Un ciclo di lettura e pubblicazione."""
        if not self.devices or time.monotonic() - self._last_device_refresh > constants.DEVICE_REFRESH_INTERVAL:
            self.refresh_devices()
        else:
            self.stations = self.api.get_power_station_list()

        for station in self.stations:
            self.mqtt.publish_device(f"ps_{station['ps_id']}", self.station_info(station),
                                     STATION_SENSORS, station_values(station))

        by_type: Dict[int, List[Dict[str, Any]]] = defaultdict(list)
        for device in self.devices:
            by_type[device["device_type"]].append(device)

        for device_type, devices in by_type.items():
            sensors = DEVICE_SENSORS[device_type]
            data = self.api.get_device_real_time_data(
                device_type, [d["ps_key"] for d in devices], [s.point_id for s in sensors])
            for device in devices:
                points = data.get(device["ps_key"])
                if not points:
                    continue
                values = {s.key: s.convert(points.get(f"p{s.point_id}")) for s in sensors}
                values.update(derived_values(device_type, values))
                self.mqtt.publish_device(device["ps_key"], self.device_info(device),
                                         sensors + DERIVED_SENSORS.get(device_type, []), values)
                _LOGGER.debug("%s: %s", device["ps_key"], values)
        _LOGGER.info("Dati aggiornati (%d dispositivi)", len(self.devices))

    # ------------------------------------------------------------- loop
    def stop(self, *_):
        self._running = False

    def _sleep(self, seconds: float):
        end = time.monotonic() + seconds
        while self._running and time.monotonic() < end:
            time.sleep(1)

    def run(self):
        while self._running:
            try:
                self.update()
                self._sleep(constants.SCAN_INTERVAL)
            except (SungrowAPIError, requests.RequestException) as err:
                _LOGGER.error("Errore iSolarCloud: %s. Riprovo tra 60 secondi", err)
                self._sleep(60)
            except Exception:  # noqa: BLE001 - il servizio non deve fermarsi
                _LOGGER.exception("Errore inatteso. Riprovo tra 60 secondi")
                self._sleep(60)


def main() -> int:
    missing = [name for name in ("APP_KEY", "API_ACCESS_KEY", "USER_ACCOUNT", "USER_PASSWORD")
               if not getattr(constants, name)]
    if missing:
        _LOGGER.error("Configurazione mancante: %s", ", ".join(missing))
        return 1

    # Il login avviene alla prima chiamata dentro run(): se all'avvio manca internet
    # (es. dopo un blackout il Raspberry riparte prima del router) il ciclo riprova da solo.
    api = SungrowAPIClient(constants.APP_KEY, constants.API_ACCESS_KEY,
                           constants.USER_ACCOUNT, constants.USER_PASSWORD)
    mqtt = MQTTClient(constants.MQTT_HOST, constants.MQTT_PORT,
                      constants.MQTT_USER, constants.MQTT_PASSWORD)
    integration = SungrowIntegration(api, mqtt)
    signal.signal(signal.SIGTERM, integration.stop)
    signal.signal(signal.SIGINT, integration.stop)

    # paho si riconnette da solo solo dopo una prima connessione riuscita
    while not mqtt.connect():
        _LOGGER.error("Broker MQTT %s:%s non raggiungibile, riprovo tra 30 secondi",
                      constants.MQTT_HOST, constants.MQTT_PORT)
        mqtt.client.loop_stop()
        integration._sleep(30)
        if not integration._running:
            return 0

    _LOGGER.info("Avvio, aggiornamento ogni %d secondi", constants.SCAN_INTERVAL)
    integration.run()
    mqtt.disconnect()
    _LOGGER.info("Arrestato")
    return 0


if __name__ == "__main__":
    sys.exit(main())
