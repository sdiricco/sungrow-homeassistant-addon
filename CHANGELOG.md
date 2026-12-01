# Changelog

Tutte le modifiche rilevanti a questo progetto saranno documentate in questo file.

## [1.1.0] - 2026-12-01

### Corretto
- `main.py` era corrotto e non partiva; `run.sh` lanciava il modulo in modo errato.
- L'add-on puntava a un'immagine Docker mai pubblicata: ora viene compilato sul dispositivo.
- Dockerfile compatibile con le immagini base 3.21 (pip con `--break-system-packages`).
- Le API restituivano unità e nomi in cinese: ora le richieste usano `lang=_en_US`.
- Credenziali MQTT lette dal servizio Mosquitto (`mqtt:need`); prima la connessione falliva.
- Rinnovo automatico del token iSolarCloud.
- Rimosse le credenziali dagli script di test (ora in `.env`, escluso da git).

### Aggiunto
- Dati in tempo reale di inverter ibrido, batteria e contatore (35 sensori).
- Sensori di energia in kWh con `state_class`, utilizzabili nella dashboard Energia.
- Stato di disponibilità (`sungrow/status`) e arresto pulito.
- Test offline e prova dal vivo (`./run_tests.sh --live`).

## [1.0.0] - 2026-01-16

### Aggiunto
- Integrazione iniziale con API Sungrow
- Supporto per autenticazione tramite app_key e api_access_key
- Recupero lista impianti fotovoltaici
- Recupero lista dispositivi per impianto
- Recupero dati in tempo reale
- Configurazione intervallo di scansione
- Supporto per architetture: armhf, armv7, aarch64, amd64, i386
- Documentazione completa in italiano

### Funzionalità
- Client API Python per tutte le funzioni Sungrow
- Loop principale con aggiornamenti periodici
- Gestione errori e logging
- Salvataggio stato in formato JSON

## Roadmap

### [1.1.0] - Pianificato
- [ ] Integrazione MQTT per Home Assistant Discovery
- [ ] Entità sensor automatiche
- [ ] Dashboard Lovelace di esempio
- [ ] Supporto per notifiche allarmi
- [ ] Cache dei dati per ridurre chiamate API

### [1.2.0] - Pianificato
- [ ] Supporto per grafici storici
- [ ] Integrazione con Energy Dashboard
- [ ] Supporto per più account Sungrow
- [ ] Automazioni predefinite

### [2.0.0] - Futuro
- [ ] Supporto per controllo inverter (se supportato da API)
- [ ] Previsioni produzione
- [ ] Integrazione con prezzi energia
- [ ] App mobile companion
