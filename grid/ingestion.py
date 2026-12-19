"""Historical GOES XRS data acquisition from NOAA NCEI."""
from datetime import date
from pathlib import Path
from urllib.request import urlopen
import hashlib
import json

def goes_xrs_url(day: date, satellite: int = 16) -> str:
    if satellite not in (16, 17, 18, 19):
        raise ValueError("Unsupported GOES-R satellite")
    stamp = day.strftime("%Y%m%d")
    return (
        "https://data.ngdc.noaa.gov/platforms/solar-space-observing-satellites/goes/"
        f"goes{satellite}/l2/data/xrsf-l2-avg1m_science/"
        f"{day:%Y/%m}/sci_xrsf-l2-avg1m_g{satellite}_d{stamp}_v2-2-2.nc"
    )

def download(url: str, destination: Path) -> dict:
    """Cache immutable raw bytes and record their provenance."""
    destination = Path(destination)
    destination.parent.mkdir(parents=True, exist_ok=True)
    with urlopen(url, timeout=60) as response:
        data = response.read()
    digest = hashlib.sha256(data).hexdigest()
    if destination.exists() and destination.read_bytes() != data:
        raise FileExistsError("Refusing to replace different raw data")
    destination.write_bytes(data)
    metadata = {"url": url, "sha256": digest, "bytes": len(data)}
    destination.with_suffix(destination.suffix + ".json").write_text(json.dumps(metadata, indent=2))
    return metadata
