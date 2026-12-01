#!/bin/bash

# Script per pubblicare su GitHub

echo "🚀 Pubblicazione Sungrow Add-on su GitHub"
echo "=========================================="
echo ""

# Controlla se git è configurato
if ! git config user.name > /dev/null 2>&1; then
    echo "⚠️  Git non configurato. Configuro..."
    git config user.name "sdiricco"
    git config user.email "your-email@example.com"  # <-- Sostituisci con la tua email
fi

# Inizializza repository
echo "📦 Inizializzazione repository..."
git init
git add .
git commit -m "Initial commit: Sungrow Home Assistant Add-on v1.0.0

Features:
- Full Sungrow API integration
- MQTT Discovery for Home Assistant
- Auto-discovery of power stations and devices
- Real-time data updates
- Support for multiple architectures
"

# Rinomina branch a main
git branch -M main

echo ""
echo "✅ Repository inizializzato!"
echo ""
echo "📋 Prossimi passi:"
echo ""
echo "1. Crea un nuovo repository su GitHub:"
echo "   https://github.com/new"
echo "   Nome suggerito: sungrow-homeassistant-addon"
echo ""
echo "2. Poi esegui questi comandi:"
echo "   git remote add origin https://github.com/sdiricco/sungrow-homeassistant-addon.git"
echo "   git push -u origin main"
echo ""
echo "3. Aggiungi i topic al repository GitHub:"
echo "   - home-assistant"
echo "   - home-assistant-addon"
echo "   - sungrow"
echo "   - solar"
echo "   - iot"
echo ""
echo "4. Nella descrizione repository metti:"
echo "   'Monitor your Sungrow solar power stations in Home Assistant'"
echo ""
