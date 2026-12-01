"""Test offline (nessuna chiamata di rete): python -m unittest discover tests"""
import json
import unittest
from unittest import mock

from sungrow_integration import constants
from sungrow_integration.api_client import SungrowAPIClient, SungrowAPIError
from sungrow_integration.main import SungrowIntegration
from sungrow_integration.mqtt_client import MQTTClient
from sungrow_integration.sensors import DEVICE_SENSORS, STATION_SENSORS, station_values

# Risposte reali di iSolarCloud (SH5.0RS + SBR064 + S100), ridotte e anonimizzate
STATION = {
    "ps_id": 1234, "ps_name": "Casa",
    "curr_power": {"unit": "kW", "value": "2.769"},
    "today_energy": {"unit": "kWh", "value": "12.6"},
    "total_energy": {"unit": "MWh", "value": "12.677"},
}
DEVICES = [
    {"device_type": 7, "ps_key": "1234_7_1_1", "device_sn": None, "device_model_code": "S100"},
    {"device_type": 22, "ps_key": "1234_22_247_1", "device_sn": "B1", "device_model_code": "WiNet-S"},
    {"device_type": 43, "ps_key": "1234_43_2_1", "device_sn": "S1", "device_model_code": "SBR064"},
    {"device_type": 14, "ps_key": "1234_14_1_1", "device_sn": "A1", "device_model_code": "SH5.0RS"},
]
REALTIME = {
    14: {"1234_14_1_1": {"ps_key": "1234_14_1_1", "p13003": "2769.0", "p13119": "1911.0",
                         "p13121": "650.0", "p13141": "1.0", "p13112": "12600.0",
                         "p13134": "12676900.0", "p18038": "-653.0"}},
    43: {"1234_43_2_1": {"ps_key": "1234_43_2_1", "p58604": "0.57", "p58601": "135.6"}},
    7: {"1234_7_1_1": {"ps_key": "1234_7_1_1", "p8018": "-653.0"}},
}


def sensor(device_type, key):
    return next(s for s in DEVICE_SENSORS[device_type] if s.key == key)


class SensorTests(unittest.TestCase):
    def test_conversions(self):
        self.assertEqual(sensor(14, "battery_soc").convert("0.57"), 57.0)
        self.assertEqual(sensor(14, "pv_energy_total").convert("12676900.0"), 12676.9)
        self.assertEqual(sensor(14, "pv_power").convert("2769.0"), 2769.0)
        self.assertIsNone(sensor(14, "pv_power").convert("--"))
        self.assertIsNone(sensor(14, "pv_power").convert(None))

    def test_station_values_normalised(self):
        self.assertEqual(station_values(STATION),
                         {"power": 2769.0, "energy_today": 12.6, "energy_total": 12677.0})
        self.assertIsNone(station_values({"curr_power": {"unit": "万度", "value": "1"}})["power"])

    def test_energy_sensors_usable_in_energy_dashboard(self):
        for sensors in [*DEVICE_SENSORS.values(), STATION_SENSORS]:
            for s in sensors:
                if s.device_class == "energy":
                    self.assertEqual((s.unit, s.state_class), ("kWh", "total_increasing"), s.key)

    def test_derived_signs(self):
        from sungrow_integration.sensors import derived_values
        charging = derived_values(14, {"battery_discharge_power": 0.0, "battery_charge_power": 1500.0,
                                       "grid_import_power": 0.0, "feed_in_power": 650.0})
        self.assertEqual(charging, {"battery_power": -1500.0, "grid_power": -650.0})
        discharging = derived_values(14, {"battery_discharge_power": 800.0, "battery_charge_power": 0.0,
                                          "grid_import_power": 200.0, "feed_in_power": 0.0})
        self.assertEqual(discharging, {"battery_power": 800.0, "grid_power": 200.0})

    def test_unique_keys_and_points(self):
        for sensors in DEVICE_SENSORS.values():
            self.assertEqual(len({s.key for s in sensors}), len(sensors))
            self.assertEqual(len({s.point_id for s in sensors}), len(sensors))


class DiscoveryTests(unittest.TestCase):
    def test_config_payload(self):
        cfg = MQTTClient.discovery_config("1234_14_1_1", sensor(14, "battery_soc"), {"name": "x"})
        self.assertEqual(cfg["unique_id"], "sungrow_1234_14_1_1_battery_soc")
        self.assertEqual(cfg["state_topic"], "sungrow/1234_14_1_1/state")
        self.assertEqual(cfg["value_template"], "{{ value_json.battery_soc }}")
        self.assertEqual(cfg["unit_of_measurement"], "%")
        self.assertEqual(cfg["device_class"], "battery")
        self.assertEqual(cfg["availability_topic"], constants.AVAILABILITY_TOPIC)


class FakeAPI:
    def __init__(self):
        self.realtime_calls = []

    def get_power_station_list(self):
        return [dict(STATION)]

    def get_device_list(self, ps_id):
        return [dict(d) for d in DEVICES]

    def get_device_real_time_data(self, device_type, ps_keys, point_ids):
        self.realtime_calls.append((device_type, ps_keys))
        return REALTIME[device_type]


class FakeMQTT:
    def __init__(self):
        self.published = {}

    def publish_device(self, device_id, device_info, sensors, values):
        self.published[device_id] = (device_info, {s.key: values.get(s.key) for s in sensors})


class IntegrationTests(unittest.TestCase):
    def test_update_publishes_station_and_supported_devices(self):
        api, mqtt = FakeAPI(), FakeMQTT()
        SungrowIntegration(api, mqtt).update()

        self.assertEqual(set(mqtt.published), {"ps_1234", "1234_14_1_1", "1234_43_2_1", "1234_7_1_1"})
        self.assertEqual(sorted(t for t, _ in api.realtime_calls), [7, 14, 43])  # WiNet-S ignorato

        info, values = mqtt.published["1234_14_1_1"]
        self.assertEqual(values["pv_power"], 2769.0)
        self.assertEqual(values["battery_soc"], 100.0)
        self.assertEqual(values["pv_energy_total"], 12676.9)
        self.assertIsNone(values["battery_temperature"])  # assente nella risposta → sconosciuto
        self.assertIsNone(values["battery_power"])  # mancano carica/scarica → sconosciuto
        self.assertIsNone(values["grid_power"])
        self.assertEqual(info["via_device"], "sungrow_ps_1234")
        self.assertEqual(info["serial_number"], "A1")

        self.assertEqual(mqtt.published["1234_43_2_1"][1]["soc"], 57.0)
        self.assertNotIn("serial_number", mqtt.published["1234_7_1_1"][0])
        self.assertEqual(mqtt.published["ps_1234"][1]["energy_total"], 12677.0)


class APIClientTests(unittest.TestCase):
    def _response(self, body):
        resp = mock.Mock()
        resp.json.return_value = body
        resp.raise_for_status.return_value = None
        return resp

    def test_relogin_when_token_expires(self):
        client = SungrowAPIClient("ak", "key", "user", "pw", base_url="https://example.invalid")
        responses = [
            {"result_code": "1", "result_data": {"token": "t1"}},
            {"result_code": "E00003", "result_msg": "token invalid"},
            {"result_code": "1", "result_data": {"token": "t2"}},
            {"result_code": "1", "result_data": {"pageList": [STATION]}},
        ]
        with mock.patch.object(client.session, "post",
                               side_effect=[self._response(r) for r in responses]) as post:
            client.login()
            self.assertEqual(client.get_power_station_list()[0]["ps_id"], 1234)
        self.assertEqual(client.token, "t2")
        last_payload = post.call_args.kwargs["json"]
        self.assertEqual((last_payload["token"], last_payload["lang"]), ("t2", "_en_US"))

    def test_login_error_raises(self):
        client = SungrowAPIClient("ak", "key", "user", "pw", base_url="https://example.invalid")
        with mock.patch.object(client.session, "post", return_value=self._response(
                {"result_code": "E916", "result_msg": "wrong password"})):
            with self.assertRaises(SungrowAPIError):
                client.login()


if __name__ == "__main__":
    unittest.main()
