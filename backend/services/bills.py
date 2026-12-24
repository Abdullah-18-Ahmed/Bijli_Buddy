from decimal import Decimal
from io import BytesIO
from uuid import UUID, uuid4
import warnings

from PIL import Image, ImageOps, UnidentifiedImageError
from pydantic import ValidationError

import db
from schemas import Bill, BillFields, BillInput
from services.household import DomainError

MAX_IMAGE_BYTES = 5 * 1024 * 1024
AMOUNTS = ("units", "total", "energy_charge", "taxes", "adjustments")
IMAGE_TYPES = {"JPEG", "PNG", "WEBP"}


def read_confirmed(connection) -> list[Bill]:
    bills = []
    for row in db.bill_rows(connection):
        item = dict(row)
        for name in AMOUNTS:
            if item[name] is not None:
                item[name] = Decimal(item[name])
        bills.append(Bill(**item))
    return bills


def compare_periods(current: Bill, bills: list[Bill]) -> dict | None:
    previous = next((bill for bill in bills if bill.period < current.period), None)
    if previous is None:
        return None
    metrics = []
    for name in AMOUNTS:
        after, before = getattr(current, name), getattr(previous, name)
        difference = after - before if after is not None and before is not None else None
        percentage = difference * 100 / before if difference is not None and before > 0 else None
        metrics.append({"field": name, "current": after, "previous": before,
                        "difference": difference, "percent_change": percentage})
    return {"previous_period": previous.period, "metrics": metrics}


def list_confirmed(path) -> list[dict]:
    with db.connect(path) as connection:
        bills = read_confirmed(connection)
        return [{**bill.model_dump(), "comparison": compare_periods(bill, bills)} for bill in bills]


def save_confirmed(path, bill: BillInput, key: str | None) -> dict:
    identifier = str(uuid4())
    if key is not None:
        try:
            parsed = UUID(key)
            if parsed.version != 4:
                raise ValueError
            identifier = str(parsed)
        except ValueError as error:
            raise DomainError(422, "invalid_save_key", "Use a valid bill save identifier.") from error
    with db.connect(path, write=True) as connection:
        bills = read_confirmed(connection)
        existing = next((row for row in bills if row.id == identifier), None)
        if existing:
            if existing.model_dump(exclude={"id"}) != bill.model_dump():
                raise DomainError(409, "duplicate_save_key", "This save identifier belongs to different bill details.")
            saved = existing
        else:
            db.insert_bill(connection, identifier, bill)
            saved = Bill(id=identifier, **bill.model_dump())
        return {"bill": saved, "comparison": compare_periods(saved, bills)}


def prepare_image(raw: bytes) -> tuple[bytes, bool]:
    if len(raw) > MAX_IMAGE_BYTES:
        raise DomainError(413, "image_too_large", "Choose an image no larger than 5 MiB.")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(BytesIO(raw)) as image:
                if image.format not in IMAGE_TYPES:
                    raise DomainError(415, "unsupported_image", "Choose a JPEG, PNG, or WebP image.")
                if max(image.size) > 4096 or image.width * image.height > 12_000_000:
                    raise DomainError(422, "image_dimensions", "Choose a smaller image or crop it before uploading.")
                image.verify()
            with Image.open(BytesIO(raw)) as image:
                first_frame = getattr(image, "n_frames", 1) > 1
                oriented = ImageOps.exif_transpose(image)
                oriented.thumbnail((3072, 3072))
                pixels = oriented.convert("RGBA")
                clean = Image.new("RGB", pixels.size, "white")
                clean.paste(pixels, mask=pixels.getchannel("A"))
                for quality in (88, 70):
                    output = BytesIO()
                    clean.save(output, "JPEG", quality=quality)
                    if output.tell() <= MAX_IMAGE_BYTES:
                        return output.getvalue(), first_frame
    except (Image.DecompressionBombError, Image.DecompressionBombWarning) as error:
        raise DomainError(422, "image_dimensions", "Choose an image with smaller dimensions.") from error
    except (UnidentifiedImageError, OSError, SyntaxError, ValueError) as error:
        raise DomainError(422, "invalid_image", "This image could not be read. Choose another file or enter the bill manually.") from error
    raise DomainError(413, "image_too_large", "Crop the image before uploading it.")


def extraction_result(extracted: dict | None, first_frame: bool = False) -> dict:
    values = dict.fromkeys(("period", *AMOUNTS))
    if extracted is None:
        return {"fields": BillFields(**values), "missing_fields": list(values),
                "explanation": "Photo analysis is unavailable. Enter the bill details manually.", "mode": "manual"}
    for name in values:
        try:
            item = BillFields.model_validate({**values, name: extracted.get(name)})
            values[name] = getattr(item, name)
        except ValidationError:
            continue
    explanation = ("Review the extracted figures against the bill. "
                   "Enter any fields that were unreadable.")
    if values["energy_charge"] is not None:
        explanation = f"The extracted energy charge is Rs. {values['energy_charge']:,.2f}. " + explanation
    if first_frame:
        explanation = "Only the first frame was reviewed. " + explanation
    return {"fields": BillFields(**values), "missing_fields": [name for name, value in values.items() if value is None],
            "explanation": explanation, "mode": "vision"}
