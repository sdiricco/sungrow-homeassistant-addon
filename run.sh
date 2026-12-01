#!/usr/bin/with-contenv bashio
# shellcheck shell=bash

bashio::log.info "Avvio Sungrow iSolarCloud..."

export APP_KEY="$(bashio::config 'app_key')"
export API_ACCESS_KEY="$(bashio::config 'api_access_key')"
export USER_ACCOUNT="$(bashio::config 'user_account')"
export USER_PASSWORD="$(bashio::config 'user_password')"
export SCAN_INTERVAL="$(bashio::config 'scan_interval' 300)"

if ! bashio::services.available "mqtt"; then
    bashio::exit.nok "Servizio MQTT non disponibile: installa e avvia l'add-on Mosquitto broker"
fi
export MQTT_HOST="$(bashio::services mqtt 'host')"
export MQTT_PORT="$(bashio::services mqtt 'port')"
export MQTT_USER="$(bashio::services mqtt 'username')"
export MQTT_PASSWORD="$(bashio::services mqtt 'password')"

cd /app || exit 1
exec python3 -m sungrow_integration.main
