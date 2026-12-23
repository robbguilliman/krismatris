"""Egna kartbilder: kontroll och rensning, vid uppladdning och vid återställning ur säkerhetskopia.

En bild utan metadata sparas exakt som den kom, byte för byte. En bild med EXIF eller XMP
(ofta mobil- och drönarfoton, med plats och kamera) vänds rätt och sparas om utan metadata,
eftersom alla som når appen kan hämta kartbilden. Färgprofilen och upplösningen behålls."""

import io
import struct
from dataclasses import dataclass

from PIL import Image, ImageOps, JpegImagePlugin

MIME_TYPES = {"PNG": "image/png", "JPEG": "image/jpeg", "WEBP": "image/webp"}
LARGE_SIDE = 6000  # px, längsta sidan
LARGE_WARNING = "Bilden är mycket stor och kan bli trög i mobilerna."
# Det här följer med vid omkodningen. Allt annat i bildens info (EXIF, XMP, text) tas bort.
KEPT_INFO = ("icc_profile", "transparency", "dpi")


class MapImageError(Exception):
    """Bilden går inte att använda. Texten visas för spelledaren."""


@dataclass(frozen=True)
class CleanImage:
    data: bytes
    mime_type: str
    warning: str | None


def clean_map_image(data: bytes) -> CleanImage:
    """Kontrollerar bilden och tar bort metadata. Ger MapImageError i stället för ett serverfel."""
    try:
        with Image.open(io.BytesIO(data)) as image:
            image_format = image.format
            image.verify()
        with Image.open(io.BytesIO(data)) as image:
            mime_type = MIME_TYPES.get(image_format or "")
            if mime_type is None:
                raise MapImageError("Bildtypen stöds inte. Välj en PNG-, JPG- eller WebP-bild")
            warning = LARGE_WARNING if max(image.size) > LARGE_SIDE else None
            # En animerad bild skulle tappa alla rutor utom den första. Den används inte som karta.
            if not has_metadata(image) or getattr(image, "is_animated", False):
                return CleanImage(data, mime_type, warning)
            cleaned = reencode(image, data)
    except MapImageError:
        raise
    except Image.DecompressionBombError as error:
        raise MapImageError(
            "Bilden har för många pixlar för att kunna öppnas. Välj en mindre bild"
        ) from error
    except Exception as error:
        # En trasig fil kan ge många olika fel inne i Pillow (OSError, SyntaxError, struct.error ...).
        # Alla betyder samma sak för spelledaren.
        raise MapImageError(
            "Bildfilen gick inte att läsa. Välj en giltig PNG-, JPG- eller WebP-bild"
        ) from error
    return CleanImage(cleaned, mime_type, warning)


def has_metadata(image: Image.Image) -> bool:
    """EXIF eller XMP, där plats, kamera och tid brukar stå."""
    return bool(image.getexif()) or any(
        key in image.info for key in ("exif", "xmp", "XML:com.adobe.xmp")
    )


def reencode(image: Image.Image, original: bytes) -> bytes:
    """Vänder bilden efter EXIF och sparar den i samma format, utan metadata."""
    upright = ImageOps.exif_transpose(image)
    kept = {key: image.info[key] for key in KEPT_INFO if key in image.info}
    upright.info = dict(kept)
    options: dict = {key: value for key, value in kept.items() if key != "transparency"}
    if image.format == "JPEG":
        options["quality"] = 95
        # subsampling="keep" kräver att det sparade är originalfilen, därför läses värdet ut här.
        sampling = JpegImagePlugin.get_sampling(image)
        if sampling != -1:
            options["subsampling"] = sampling
    elif image.format == "WEBP":
        if is_lossless_webp(original):
            options["lossless"] = True
        else:
            options["quality"] = 95
    elif "transparency" in kept:
        options["transparency"] = kept["transparency"]
    buffer = io.BytesIO()
    upright.save(buffer, format=image.format, **options)
    return buffer.getvalue()


def is_lossless_webp(data: bytes) -> bool:
    """En förlustfri WebP har bilddatat i ett VP8L-block. Blocken läses ett i taget."""
    position = 12  # efter RIFF, storleken och WEBP
    while position + 8 <= len(data):
        fourcc = data[position : position + 4]
        (size,) = struct.unpack("<I", data[position + 4 : position + 8])
        if fourcc == b"VP8L":
            return True
        if fourcc == b"VP8 ":
            return False
        position += 8 + size + (size & 1)
    return False
