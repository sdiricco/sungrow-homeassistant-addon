# Sungrow iSolarCloud – Home Assistant Add-on

Porta in Home Assistant i dati in tempo reale dell'impianto fotovoltaico Sungrow letti dalle
OpenAPI di iSolarCloud: produzione, consumi, scambio con la rete, batteria. I sensori vengono
creati in automatico tramite MQTT Discovery e sono pronti per la dashboard **Energia**.

Testato con inverter ibrido **SH5.0RS**, batteria **SBR064**, contatore **S100**, modulo **WiNet-S**.

## Requisiti

1. Add-on **Mosquitto broker** installato e avviato (Impostazioni → Componenti aggiuntivi → Store).
2. Integrazione **MQTT** configurata (Home Assistant la propone in automatico dopo Mosquitto).
3. Credenziali dal [portale sviluppatori iSolarCloud](https://developer-api.isolarcloud.com/):
   `app_key` e `api_access_key`, più utente e password del tuo account iSolarCloud.

## Installazione

**Da GitHub:** Impostazioni → Componenti aggiuntivi → Store → ⋮ → Repository → aggiungi
`https://github.com/sdiricco/sungrow-homeassistant-addon`, poi installa "Sungrow iSolarCloud".

**In locale** (senza pubblicare): copia questa cartella in `/addons/sungrow` sul Raspberry
(add-on *Samba share* o *Advanced SSH*) **senza** `venv/`, `.env` e `.git/`, poi
Store → ⋮ → *Controlla aggiornamenti*: compare sotto "Componenti aggiuntivi locali".

In entrambi i casi l'immagine viene compilata sul dispositivo (qualche minuto la prima volta).

## Configurazione

```yaml
app_key: "..."
api_access_key: "..."
user_account: "..."
user_password: "..."
scan_interval: 300   # secondi, 60–3600 (iSolarCloud aggiorna i dati ogni 5 minuti)
```

## Sensori

| Dispositivo | Sensori |
|---|---|
| Impianto | potenza attuale, produzione oggi/totale |
| Inverter ibrido | potenza FV, uscita inverter, consumo casa, immissione, prelievo, scambio contatore, carica/scarica batteria, livello e salute batteria, temperature, autosufficienza e autoconsumo oggi, energia giornaliera e totale (FV, casa, immessa, prelevata, batteria in/out) |
| Batteria | tensione, corrente, temperatura, livello, salute |
| Contatore | potenza attiva (negativa = immissione) |

### Dashboard Energia

| Campo | Sensore |
|---|---|
| Consumo dalla rete | *Energia prelevata totale* |
| Immissione in rete | *Energia immessa totale* |
| Produzione solare | *Produzione totale* (inverter) |
| Batteria: energia in / out | *Energia caricata / scaricata dalla batteria totale* |

## Sviluppo

```bash
./run_tests.sh          # test offline
./run_tests.sh --live   # anche prova contro iSolarCloud
```

Per la prova dal vivo crea un file `.env` (escluso da git) con
`APP_KEY`, `API_ACCESS_KEY`, `USER_ACCOUNT`, `USER_PASSWORD`.

## Licenza

MIT – vedi [LICENSE](LICENSE).
