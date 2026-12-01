"""Definizione dei sensori pubblicati in Home Assistant.

I point id vengono da getOpenPointInfo (device_type 14 = inverter ibrido,
43 = batteria, 7 = contatore). L'API restituisce i valori con chiave "p<point_id>".
"""
from dataclasses import dataclass
from typing import Any, Dict, List, Optional

POWER = dict(device_class="power", unit="W", state_class="measurement")
ENERGY = dict(device_class="energy", unit="kWh", state_class="total_increasing", scale=0.001)
PERCENT = dict(unit="%", state_class="measurement", scale=100)
TEMPERATURE = dict(device_class="temperature", unit="°C", state_class="measurement")


@dataclass(frozen=True)
class SensorDef:
    key: str
    name: str
    point_id: str
    device_class: Optional[str] = None
    unit: Optional[str] = None
    state_class: Optional[str] = None
    scale: float = 1.0
    precision: Optional[int] = None
    icon: Optional[str] = None

    def convert(self, raw: Any) -> Optional[float]:
        """Converte il valore grezzo dell'API (stringa) nell'unità del sensore."""
        if raw in (None, "", "--"):
            return None
        try:
            value = float(raw) * self.scale
        except (TypeError, ValueError):
            return None
        return round(value, self.precision if self.precision is not None else 3)


def _s(key, name, point_id, base=None, **kw) -> SensorDef:
    return SensorDef(key=key, name=name, point_id=point_id, **{**(base or {}), **kw})


DEVICE_SENSORS: Dict[int, List[SensorDef]] = {
    # Inverter ibrido (es. SH5.0RS)
    14: [
        _s("pv_power", "Potenza fotovoltaico", "13003", POWER, icon="mdi:solar-power"),
        _s("ac_power", "Potenza uscita inverter", "13011", POWER),
        _s("load_power", "Potenza consumo casa", "13119", POWER, icon="mdi:home-lightning-bolt"),
        _s("feed_in_power", "Potenza immessa in rete", "13121", POWER, icon="mdi:transmission-tower-export"),
        _s("grid_import_power", "Potenza prelevata dalla rete", "13149", POWER, icon="mdi:transmission-tower-import"),
        _s("meter_power", "Potenza scambio rete (contatore)", "18038", POWER, icon="mdi:meter-electric"),
        _s("battery_charge_power", "Potenza carica batteria", "13126", POWER, icon="mdi:battery-arrow-up"),
        _s("battery_discharge_power", "Potenza scarica batteria", "13150", POWER, icon="mdi:battery-arrow-down"),
        _s("battery_soc", "Livello batteria", "13141", PERCENT, device_class="battery", precision=1),
        _s("battery_soh", "Salute batteria", "13142", PERCENT, precision=1, icon="mdi:battery-heart-variant"),
        _s("battery_temperature", "Temperatura batteria", "13143", TEMPERATURE),
        _s("inverter_temperature", "Temperatura inverter", "13019", TEMPERATURE),
        _s("self_sufficiency_today", "Autosufficienza oggi", "13172", PERCENT, precision=1, icon="mdi:home-percent"),
        _s("self_consumption_today", "Autoconsumo oggi", "13144", PERCENT, precision=1, icon="mdi:solar-power-variant"),
        # Energia giornaliera (si azzera a mezzanotte: total_increasing gestisce il reset)
        _s("pv_energy_today", "Produzione oggi", "13112", ENERGY),
        _s("load_energy_today", "Consumo casa oggi", "13199", ENERGY),
        _s("feed_in_energy_today", "Energia immessa oggi", "13122", ENERGY),
        _s("grid_import_energy_today", "Energia prelevata oggi", "13147", ENERGY),
        _s("battery_charge_energy_today", "Energia caricata in batteria oggi", "13028", ENERGY),
        _s("battery_discharge_energy_today", "Energia scaricata dalla batteria oggi", "13029", ENERGY),
        # Contatori totali (da usare nella dashboard Energia)
        _s("pv_energy_total", "Produzione totale", "13134", ENERGY),
        _s("load_energy_total", "Consumo casa totale", "13130", ENERGY),
        _s("feed_in_energy_total", "Energia immessa totale", "13125", ENERGY),
        _s("grid_import_energy_total", "Energia prelevata totale", "13148", ENERGY),
        _s("battery_charge_energy_total", "Energia caricata in batteria totale", "13034", ENERGY),
        _s("battery_discharge_energy_total", "Energia scaricata dalla batteria totale", "13035", ENERGY),
    ],
    # Batteria (es. SBR064)
    43: [
        _s("voltage", "Tensione", "58601", device_class="voltage", unit="V", state_class="measurement"),
        _s("current", "Corrente", "58602", device_class="current", unit="A", state_class="measurement"),
        _s("temperature", "Temperatura", "58603", TEMPERATURE),
        _s("soc", "Livello", "58604", PERCENT, device_class="battery", precision=1),
        _s("soh", "Salute", "58605", PERCENT, precision=1, icon="mdi:battery-heart-variant"),
    ],
    # Contatore (es. S100). I contatori di energia 8030/8031 non vengono valorizzati
    # dall'S100 via iSolarCloud: usare i totali dell'inverter (13148/13125).
    7: [
        _s("active_power", "Potenza attiva (negativa = immissione)", "8018", POWER,
           icon="mdi:meter-electric"),
    ],
}

# Sensori calcolati da altri valori dello stesso dispositivo (nessun point id).
# "battery_power" segue la convenzione della dashboard Energia (modalità Standard):
# positivo = la batteria si scarica verso la casa, negativo = si carica.
DERIVED_SENSORS: Dict[int, List[SensorDef]] = {
    14: [
        _s("battery_power", "Potenza batteria", "", POWER, icon="mdi:home-battery"),
        _s("grid_power", "Potenza rete", "", POWER, icon="mdi:transmission-tower"),
    ],
}


def derived_values(device_type: int, values: Dict[str, Optional[float]]) -> Dict[str, Optional[float]]:
    """Calcola i sensori derivati a partire dai valori già convertiti."""

    def diff(plus: str, minus: str) -> Optional[float]:
        a, b = values.get(plus), values.get(minus)
        return None if a is None or b is None else round(a - b, 3)

    if device_type == 14:
        return {
            "battery_power": diff("battery_discharge_power", "battery_charge_power"),
            # positivo = prelievo dalla rete, negativo = immissione
            "grid_power": diff("grid_import_power", "feed_in_power"),
        }
    return {}


DEVICE_TYPE_MODEL = {14: "Inverter ibrido", 43: "Batteria", 7: "Contatore"}

# Unità restituite da getPowerStationList → fattore verso W / kWh
_POWER_UNITS = {"W": 1, "kW": 1000, "MW": 1_000_000}
_ENERGY_UNITS = {"Wh": 0.001, "kWh": 1, "MWh": 1000, "GWh": 1_000_000}


def station_values(station: Dict[str, Any]) -> Dict[str, Optional[float]]:
    """Dati riassuntivi dell'impianto, normalizzati in W e kWh."""

    def norm(field: str, table: Dict[str, float]) -> Optional[float]:
        item = station.get(field) or {}
        factor = table.get(item.get("unit"))
        try:
            return round(float(item.get("value")) * factor, 3) if factor else None
        except (TypeError, ValueError):
            return None

    return {
        "power": norm("curr_power", _POWER_UNITS),
        "energy_today": norm("today_energy", _ENERGY_UNITS),
        "energy_total": norm("total_energy", _ENERGY_UNITS),
    }


STATION_SENSORS: List[SensorDef] = [
    SensorDef("power", "Potenza attuale", "", **POWER, icon="mdi:solar-power"),
    SensorDef("energy_today", "Produzione oggi", "", device_class="energy", unit="kWh",
              state_class="total_increasing"),
    SensorDef("energy_total", "Produzione totale", "", device_class="energy", unit="kWh",
              state_class="total_increasing"),
]
