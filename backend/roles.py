"""Roller: spelledare, spelare och publik. Servern avgör rollen med koden i X-Access-Code.

IP-adressen går inte att använda, för genom Vite-proxyn kommer alla anrop från localhost.
"""

import secrets
import socket
from dataclasses import dataclass
from typing import Annotated, Literal

from fastapi import Depends, Header, HTTPException

from db import open_db
from settings import read_setting

# Används bara när GM_CODE saknas i .env. Ny varje gång servern startar.
RANDOM_GM_CODE = secrets.token_urlsafe(8)


@dataclass(frozen=True)
class Role:
    """Vem som frågar. Bara en spelare har aktör och scenario."""

    name: Literal["gm", "player", "public"]
    actor_id: int | None = None
    scenario_id: int | None = None


GM = Role("gm")
PUBLIC = Role("public")


def read_gm_code() -> str:
    """Koden ur .env läses vid varje anrop, så servern behöver inte startas om."""
    return read_setting("GM_CODE") or RANDOM_GM_CODE


def describe_gm_code() -> str:
    """Raden som skrivs ut i terminalen när servern startar."""
    if read_setting("GM_CODE"):
        return "Spelledarkod: den som står efter GM_CODE i backend/.env"
    return (
        f"Spelledarkod: {RANDOM_GM_CODE}\n"
        "Koden byts vid varje start. Skriv en egen efter GM_CODE= i backend/.env för att slippa."
    )


def get_role(x_access_code: Annotated[str | None, Header()] = None) -> Role:
    """FastAPI läser headern X-Access-Code och skickar in den här."""
    if not x_access_code:
        return PUBLIC
    # compare_digest tar lika lång tid oavsett hur mycket av koden som är rätt.
    if secrets.compare_digest(x_access_code.encode(), read_gm_code().encode()):
        return GM
    with open_db() as connection:
        actor = connection.execute(
            "SELECT id, scenario_id FROM actors WHERE access_code = ?", (x_access_code,)
        ).fetchone()
    if actor is None:
        raise HTTPException(status_code=401, detail="Fel kod")
    return Role("player", actor_id=actor["id"], scenario_id=actor["scenario_id"])


def require_gm(role: Annotated[Role, Depends(get_role)]) -> None:
    """Släpper bara igenom spelledaren."""
    if role.name != "gm":
        raise HTTPException(status_code=403, detail="Det här kräver spelledarkoden")


def require_participant(role: Annotated[Role, Depends(get_role)]) -> None:
    """Släpper igenom spelledaren och spelarna, inte publiken."""
    if role.name == "public":
        raise HTTPException(status_code=403, detail="Det här kräver en kod")


def require_player(role: Annotated[Role, Depends(get_role)]) -> None:
    """Släpper bara igenom spelare. Spelledaren har ett eget fält för motargument."""
    if role.name != "player":
        raise HTTPException(status_code=403, detail="Det här är bara för spelare")


def require_own_scenario(role: Role, scenario_id: int) -> None:
    """En spelare hör bara till ett scenario."""
    if role.name == "player" and role.scenario_id != scenario_id:
        raise HTTPException(status_code=403, detail="Din länk gäller ett annat scenario")


def owns_actor(role: Role, actor_id: int | None) -> bool:
    """Spelledaren får se och göra allt. En spelare bara det som hör till den egna aktören."""
    # En neutral markör har ingen ägare, och publiken har ingen aktör. None är inte en träff.
    return role.name == "gm" or (actor_id is not None and role.actor_id == actor_id)


def require_own_actor(role: Role, actor_id: int) -> None:
    if not owns_actor(role, actor_id):
        raise HTTPException(status_code=403, detail="Handlingen hör till en annan aktör")


# Skrivs vid varje adress som bara spelledaren får använda: dependencies=GM_ONLY
GM_ONLY = [Depends(require_gm)]
# Adresser som även en spelare får använda. Där kontrollerar funktionen själv aktören.
PARTICIPANTS = [Depends(require_participant)]
PLAYERS_ONLY = [Depends(require_player)]
# Skrivs som role: CurrentRole i funktioner som behöver veta vem som frågar.
CurrentRole = Annotated[Role, Depends(get_role)]


def local_addresses() -> list[str]:
    """Datorns IPv4-adresser i lokala nätverket, den troligaste först."""
    addresses = []
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as probe:
        try:
            # Inget skickas. Datorn väljer bara vilket nätverkskort den skulle ha använt.
            probe.connect(("10.255.255.255", 1))
            addresses.append(probe.getsockname()[0])
        except OSError:
            pass  # inget nätverk
    try:
        addresses += socket.gethostbyname_ex(socket.gethostname())[2]
    except OSError:
        pass
    # 127 är datorn själv och 169.254 betyder att nätverkskortet saknar riktig adress.
    usable = [ip for ip in addresses if not ip.startswith(("127.", "169.254.", "0."))]
    return list(dict.fromkeys(usable))  # tar bort dubbletter men behåller ordningen
