"""Roller: spelledare, spelare och publik. Servern avgör rollen med koden i X-Access-Code.

IP-adressen går inte att använda, för genom Vite-proxyn kommer alla anrop från localhost.
"""

import secrets
import socket
from dataclasses import dataclass
from typing import Annotated, Literal

from fastapi import Depends, Header, HTTPException, Request

from db import open_db
from security import guard
from settings import read_setting

# Används bara när GM_CODE saknas i .env. Ny varje gång servern startar.
RANDOM_GM_CODE = secrets.token_urlsafe(8)
SHORT_CODE = 12  # kortare än så är lätt att gissa


@dataclass(frozen=True)
class Role:
    """Vem som frågar. Spelare och lagmedlem har aktör och scenario; sekreterare har scenario."""

    name: Literal["gm", "scribe", "player", "viewer", "public"]
    actor_id: int | None = None
    scenario_id: int | None = None


GM = Role("gm")
PUBLIC = Role("public")


def is_facilitator(role: Role) -> bool:
    """Spelledare (master) eller sekreterare (servant)."""
    return role.name in ("gm", "scribe")


def read_gm_code() -> str:
    """Koden ur .env läses vid varje anrop, så servern behöver inte startas om."""
    return read_setting("GM_CODE") or RANDOM_GM_CODE


def describe_gm_code() -> str:
    """Raden som skrivs ut i terminalen när servern startar."""
    if code := read_setting("GM_CODE"):
        text = "Spelledarkod: den som står efter GM_CODE i backend/.env"
        if len(code) < SHORT_CODE:
            text += f"\nKoden är kort. Byt till minst {SHORT_CODE} tecken om andra når ert nätverk."
        return text
    return (
        f"Spelledarkod: {RANDOM_GM_CODE}\n"
        "Koden byts vid varje start. Skriv en egen efter GM_CODE= i backend/.env för att slippa."
    )


def get_role(request: Request, x_access_code: Annotated[str | None, Header()] = None) -> Role:
    """FastAPI läser headern X-Access-Code och skickar in den här. Den som gissar koder spärras."""
    if not x_access_code or from_this_computer(request):
        return find_role(x_access_code)
    device = request.client.host if request.client else "unknown"
    if guard.is_blocked(device, x_access_code):
        raise HTTPException(
            status_code=429, detail="För många felaktiga koder. Vänta tio minuter och försök igen"
        )
    try:
        role = find_role(x_access_code)
    except HTTPException:
        guard.add_wrong(device, x_access_code)
        raise
    guard.add_known(device, x_access_code)
    return role


def from_this_computer(request: Request) -> bool:
    """Kommer anropet från datorn som kör appen? Ger aldrig en roll. Genom Vite-proxyn är svaret
    alltid ja, så spärren gäller bara när appen körs med startfilerna."""
    host = request.client.host if request.client else ""
    # Öppnar spelledaren datorns nätverksadress på samma dator är avsändare och mottagare lika.
    receiver = (request.scope.get("server") or ("",))[0]
    return host in ("127.0.0.1", "::1", receiver)


def find_role(x_access_code: str | None) -> Role:
    """Rollen som koden ger. Fel kod ger 401."""
    if not x_access_code:
        return PUBLIC
    # compare_digest tar lika lång tid oavsett hur mycket av koden som är rätt.
    if secrets.compare_digest(x_access_code.encode(), read_gm_code().encode()):
        return GM
    with open_db() as connection:
        actor = connection.execute(
            "SELECT id, scenario_id FROM actors WHERE access_code = ?", (x_access_code,)
        ).fetchone()
        if actor is not None:
            return Role("player", actor_id=actor["id"], scenario_id=actor["scenario_id"])
        viewer = connection.execute(
            "SELECT id, scenario_id FROM actors WHERE view_code = ?", (x_access_code,)
        ).fetchone()
        if viewer is not None:
            return Role("viewer", actor_id=viewer["id"], scenario_id=viewer["scenario_id"])
        scenario = connection.execute(
            "SELECT id FROM scenarios WHERE scribe_code = ?", (x_access_code,)
        ).fetchone()
    if scenario is not None:
        return Role("scribe", scenario_id=scenario["id"])
    raise HTTPException(status_code=401, detail="Fel kod")


def require_gm(role: Annotated[Role, Depends(get_role)]) -> None:
    """Släpper bara igenom spelledaren (master)."""
    if role.name != "gm":
        raise HTTPException(status_code=403, detail="Det här kräver spelledarkoden")


def require_facilitator(role: Annotated[Role, Depends(get_role)]) -> None:
    """Släpper igenom spelledare och sekreterare."""
    if not is_facilitator(role):
        raise HTTPException(status_code=403, detail="Det här kräver spelledar- eller sekreterarkoden")


def require_participant(role: Annotated[Role, Depends(get_role)]) -> None:
    """Släpper igenom spelledaren, sekreteraren och skrivande spelare, inte publik eller läsvy."""
    if role.name == "public":
        raise HTTPException(status_code=403, detail="Det här kräver en kod")
    if role.name == "viewer":
        raise HTTPException(status_code=403, detail="Läsvyn kan inte göra ändringar")


def require_player(role: Annotated[Role, Depends(get_role)]) -> None:
    """Släpper bara igenom skrivande spelare. Spelledaren har ett eget fält för motargument."""
    if role.name != "player":
        raise HTTPException(status_code=403, detail="Det här är bara för spelare")


def require_own_scenario(role: Role, scenario_id: int) -> None:
    """En spelare, lagmedlem eller sekreterare hör bara till en enda omgång."""
    if role.name in ("player", "viewer", "scribe") and role.scenario_id != scenario_id:
        raise HTTPException(status_code=403, detail="Din länk gäller ett annat scenario")


def owns_actor(role: Role, actor_id: int | None) -> bool:
    """Spelledare och sekreterare får hantera alla aktörer i sin omgång. En spelare bara sin egen."""
    # En neutral markör har ingen ägare, och publiken har ingen aktör. None är inte en träff.
    return is_facilitator(role) or (actor_id is not None and role.actor_id == actor_id)


def require_own_actor(role: Role, actor_id: int) -> None:
    if not owns_actor(role, actor_id):
        raise HTTPException(status_code=403, detail="Handlingen hör till en annan aktör")


# Skrivs vid varje adress som bara spelledaren får använda: dependencies=GM_ONLY
GM_ONLY = [Depends(require_gm)]
# Adresser för både spelledare (master) och sekreterare (servant). Funktionen kontrollerar omgången.
FACILITATORS = [Depends(require_facilitator)]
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
