"""Granska ett underlag innan det sparas, och byta karta på det."""

from pydantic import ValidationError

from models import MAX_TOKEN_LABEL
from packages import (
    PackageError,
    PackagePreview,
    ScenarioPackage,
    describe_errors,
    parse_package,
    read_map_choice,
    token_places,
)
from package_text import write_text
from zones import DEFAULT_MAP, MAP_TEMPLATES, MapTemplate, pick_start, place_zones, zone_at

NO_MAP = "ingen"  # i adressen, i stället för en kartmalls id


def preview_package(content: bytes, map_choice: str | None) -> PackagePreview:
    """Hur underlaget tolkas. map_choice är kartan som spelledaren har valt i granskningen,
    NO_MAP för ingen karta, eller None för det som står i underlaget."""
    package = parse_package(content)
    map_chosen, suggested_map = read_map_choice(content, package)
    moved: list[str] = []
    if map_choice == NO_MAP:
        package = remove_map(package)
    elif map_choice is not None:
        package, moved = change_map(package, map_choice)
    return build_preview(package, map_chosen or map_choice is not None, suggested_map, moved)


def build_preview(
    package: ScenarioPackage,
    map_chosen: bool = True,
    suggested_map: str | None = None,
    moved_zones: list[str] | None = None,
) -> PackagePreview:
    return PackagePreview(
        package=package,
        text=write_text(package.model_dump()),
        zones=package.placed_zones(),
        places=token_places(package),
        map_chosen=map_chosen,
        suggested_map=suggested_map,
        moved_zones=moved_zones or [],
    )


def remove_map(package: ScenarioPackage) -> ScenarioPackage:
    """Utan markörer visas ingen karta. Zonerna behålls, så att platserna har namn."""
    fixed = MAP_TEMPLATES[package.map_template].fixed
    return update(package, tokens=[], map_template=DEFAULT_MAP if fixed else package.map_template)


def change_map(package: ScenarioPackage, map_id: str) -> tuple[ScenarioPackage, list[str]]:
    """Paketet på en annan karta, och namnen på zonerna som inte kunde behålla sin plats."""
    target = MAP_TEMPLATES.get(map_id)
    if target is None:
        raise PackageError("Kartan finns inte")
    zones, moved = fit_zones(package, target)
    placed = place_zones(target.id, zones)
    if not package.tokens:
        tokens = [
            {
                "label": actor.name[:MAX_TOKEN_LABEL],
                "actor": actor.name,
                "zone": pick_start(placed, index).name,
            }
            for index, actor in enumerate(package.actors)
        ]
    elif map_id == package.map_template:
        tokens = [token.model_dump() for token in package.tokens]
    else:
        names = {zone["name"] for zone in zones}
        tokens = []
        for token, old in zip(package.tokens, token_places(package)):
            if token.zone in names:  # markören följer med sin zon
                place = {"zone": token.zone, "x": None, "y": None}
            else:  # annars står den kvar på samma ställe på skärmen
                found = zone_at(placed, old.x, old.y)
                place = {"zone": found.name if found else None, "x": old.x, "y": old.y}
            tokens.append(token.model_dump() | place)
    return update(package, map_template=map_id, zones=zones, tokens=tokens), moved


def fit_zones(package: ScenarioPackage, target: MapTemplate) -> tuple[list[dict], list[str]]:
    """Zonerna på den nya kartan. En zon behåller sin plats om den nya kartan har en likadan, till
    exempel norr. Annars får den en ledig."""
    if target.fixed:
        return [], []
    if not package.zones:  # platserna får heta det som de heter på kartan
        return [
            {"slot": place.slot, "name": place.label[0].upper() + place.label[1:], "supports": ""}
            for place in target.slots
        ], []
    if len(package.zones) > len(target.slots):
        raise PackageError(
            f"Kartan {target.name} har {len(target.slots)} platser, men scenariot har "
            f"{len(package.zones)} zoner. Välj en annan karta"
        )
    old = MAP_TEMPLATES[package.map_template]
    slots = {place.label: place.slot for place in target.slots}
    kept = [slots.get(old.get_slot(zone.slot).label) for zone in package.zones]
    free = [slot for slot in slots.values() if slot not in kept]
    zones, moved = [], []
    for zone, slot in zip(package.zones, kept):
        if slot is None:
            slot = free.pop(0)
            moved.append(zone.name)
        zones.append(zone.model_dump() | {"slot": slot})
    return zones, moved


def update(package: ScenarioPackage, **changes: object) -> ScenarioPackage:
    """Ett nytt paket med ändringarna, kontrollerat på samma sätt som vid import."""
    try:
        return ScenarioPackage.model_validate(package.model_dump() | changes)
    except ValidationError as error:
        raise PackageError(describe_errors(error)) from error
