#!/bin/bash
# Som starta.command, men öppnar appen för mobiler och datorer i samma nätverk.
exec "$(dirname "$0")/starta.command" --med-spelare
