# Sungrow iSolarCloud

Legge i dati dell'impianto Sungrow da iSolarCloud e li pubblica in Home Assistant via MQTT.

## Prima di iniziare

- Installa e avvia l'add-on **Mosquitto broker** e configura l'integrazione **MQTT**.
  Senza broker l'add-on si ferma con il messaggio "Servizio MQTT non disponibile".
- Ottieni `app_key` e `api_access_key` dal portale sviluppatori iSolarCloud.

## Opzioni

| Opzione | Descrizione |
|---|---|
| `app_key` | App key dell'applicazione creata sul portale sviluppatori |
| `api_access_key` | Access key (secret) dell'applicazione |
| `user_account` | Utente iSolarCloud (lo stesso dell'app) |
| `user_password` | Password iSolarCloud |
| `scan_interval` | Secondi tra un aggiornamento e l'altro (60–3600, default 300) |

## Come funziona

All'avvio l'add-on fa il login, trova impianti e dispositivi (inverter ibrido, batteria,
contatore) e annuncia i sensori a Home Assistant. Poi a ogni intervallo legge i valori in tempo
reale. Il token viene rinnovato in automatico; l'elenco dei dispositivi viene riletto ogni ora.
Se l'add-on si ferma, i sensori diventano "non disponibili".

## Problemi comuni

- **Login fallito**: verifica utente/password e le due chiavi; l'add-on usa il server europeo
  `gateway.isolarcloud.eu`.
- **Nessun sensore in Home Assistant**: controlla che l'integrazione MQTT sia configurata e
  guarda il log dell'add-on (deve comparire "Discovery inviata per ...").
- **Valori "sconosciuto"**: iSolarCloud non ha restituito quel dato per il tuo modello.
