#!/bin/bash
# För Mac och Linux. Samma sak som starta.bat.
cd "$(dirname "$0")" || exit 1
if ! command -v python3 >/dev/null; then
  echo "Python saknas på den här datorn. Hämta det på https://www.python.org/downloads/"
  read -r -p "Tryck på Enter för att stänga."
  exit 1
fi
python3 backend/start.py "$@" || read -r -p "Tryck på Enter för att stänga."
