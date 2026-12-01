"""Client per le OpenAPI di iSolarCloud."""
import logging
from typing import Any, Dict, List, Optional

import requests

from . import constants

_LOGGER = logging.getLogger(__name__)


class SungrowAPIError(Exception):
    """Errore restituito dall'API iSolarCloud."""

    def __init__(self, endpoint: str, code: Any, message: Any):
        super().__init__(f"{endpoint}: [{code}] {message}")
        self.code = code
        self.message = message


class SungrowAPIClient:
    """Client iSolarCloud con login e rinnovo automatico del token."""

    def __init__(self, app_key: str, api_access_key: str, username: str, password: str,
                 base_url: str = constants.API_BASE_URL):
        self.app_key = app_key
        self.username = username
        self.password = password
        self.base_url = base_url.rstrip("/")
        self.token: Optional[str] = None
        self.session = requests.Session()
        self.session.headers.update({
            "Content-Type": "application/json",
            "x-access-key": api_access_key,
            "sys_code": constants.API_SYS_CODE,
        })

    # ------------------------------------------------------------------ core
    def _raw_post(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        payload = {"appkey": self.app_key, "lang": constants.API_LANG, **data}
        response = self.session.post(f"{self.base_url}/{endpoint}", json=payload,
                                     timeout=constants.API_TIMEOUT)
        response.raise_for_status()
        body = response.json()
        if str(body.get("result_code")) != "1":
            raise SungrowAPIError(endpoint, body.get("result_code"), body.get("result_msg"))
        return body.get("result_data") or {}

    def login(self) -> Dict[str, Any]:
        """Esegue il login e memorizza il token."""
        data = self._raw_post("login", {
            "user_account": self.username,
            "user_password": self.password,
        })
        token = data.get("token")
        if not token:
            raise SungrowAPIError("login", data.get("login_state"), "token mancante nella risposta")
        self.token = token
        _LOGGER.info("Login iSolarCloud riuscito (utente %s)", data.get("user_account"))
        return data

    def _call(self, endpoint: str, data: Dict[str, Any]) -> Dict[str, Any]:
        """Chiamata autenticata; se il token è scaduto rifà il login e riprova una volta."""
        if not self.token:
            self.login()
        try:
            return self._raw_post(endpoint, {"token": self.token, **data})
        except SungrowAPIError as err:
            _LOGGER.warning("%s fallita (%s), rinnovo il token e riprovo", endpoint, err)
            self.login()
            return self._raw_post(endpoint, {"token": self.token, **data})

    # ------------------------------------------------------------- endpoints
    def get_power_station_list(self) -> List[Dict[str, Any]]:
        """Elenco impianti con i dati riassuntivi (potenza, energia di oggi e totale...)."""
        data = self._call("getPowerStationList", {"curPage": 1, "size": 100})
        return data.get("pageList") or []

    def get_device_list(self, ps_id: Any) -> List[Dict[str, Any]]:
        """Dispositivi di un impianto (inverter, batteria, contatore, modulo di comunicazione)."""
        data = self._call("getDeviceList", {"curPage": 1, "size": 100, "ps_id": str(ps_id)})
        return data.get("pageList") or []

    def get_device_real_time_data(self, device_type: int, ps_keys: List[str],
                                  point_ids: List[str]) -> Dict[str, Dict[str, Any]]:
        """Valori in tempo reale; restituisce {ps_key: {"p13003": "2769.0", ...}}."""
        data = self._call("getDeviceRealTimeData", {
            "device_type": device_type,
            "ps_key_list": ps_keys,
            "point_id_list": point_ids,
        })
        if data.get("fail_ps_key_list"):
            _LOGGER.warning("Dati non disponibili per: %s", data["fail_ps_key_list"])
        result = {}
        for item in data.get("device_point_list") or []:
            point = item.get("device_point", item)
            if point.get("ps_key"):
                result[point["ps_key"]] = point
        return result

    def get_open_point_info(self, device_type: int) -> List[Dict[str, Any]]:
        """Elenco dei punti di misura disponibili per un tipo di dispositivo."""
        data = self._call("getOpenPointInfo", {"device_type": device_type, "type": 2,
                                               "curPage": 1, "size": 999})
        return data.get("pageList") or []
