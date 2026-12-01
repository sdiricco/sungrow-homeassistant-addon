"""Prova dal vivo contro iSolarCloud (senza MQTT): stampa i valori che finirebbero in HA.

Le credenziali vengono lette dalle variabili d'ambiente (vedi run_tests.sh e .env).
"""
import sys

from sungrow_integration import constants
from sungrow_integration.api_client import SungrowAPIClient
from sungrow_integration.main import SungrowIntegration
from sungrow_integration.sensors import DEVICE_SENSORS, STATION_SENSORS


class PrintMQTT:
    def publish_device(self, device_id, device_info, sensors, values):
        print(f"\n== {device_info['name']} ({device_id})")
        for s in sensors:
            print(f"   {s.name:<42} {values.get(s.key)!s:>12} {s.unit or ''}")


def main() -> int:
    if not all([constants.APP_KEY, constants.API_ACCESS_KEY, constants.USER_ACCOUNT,
                constants.USER_PASSWORD]):
        print("Mancano APP_KEY, API_ACCESS_KEY, USER_ACCOUNT o USER_PASSWORD (crea il file .env)")
        return 1
    api = SungrowAPIClient(constants.APP_KEY, constants.API_ACCESS_KEY,
                           constants.USER_ACCOUNT, constants.USER_PASSWORD)
    api.login()
    SungrowIntegration(api, PrintMQTT()).update()
    return 0


if __name__ == "__main__":
    sys.exit(main())
