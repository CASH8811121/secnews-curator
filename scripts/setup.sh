#!/usr/bin/env bash
# Setup script del entorno cloud. Se ejecuta al crear el sandbox de cada corrida.
set -e
pip install -r requirements.txt
mkdir -p state
