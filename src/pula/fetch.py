"""Download the source files into data/raw/.

Files that already exist are left alone, so re-running is cheap and a reviewer
can drop a manually downloaded CSV in place without needing Kaggle credentials.
"""

from __future__ import annotations

import json
import logging
import os
from pathlib import Path

import requests
from dotenv import load_dotenv

from pula import config

log = logging.getLogger(__name__)

MANUAL_CROP_STEPS = f"""
Could not download the crop CSV automatically.

Either set Kaggle credentials (see .env.example) and re-run, or download it by hand:
  1. Open https://www.kaggle.com/datasets/{config.KAGGLE_DATASET}
  2. Click Download and unzip the archive.
  3. Save crop_production.csv as:
       {config.CROP_CSV}
  4. Re-run the pipeline.
"""


class FetchError(RuntimeError):
    """A source file could not be fetched. The message tells the user what to do."""


def _has_kaggle_credentials() -> bool:
    if os.environ.get("KAGGLE_API_TOKEN"):
        return True
    if os.environ.get("KAGGLE_USERNAME") and os.environ.get("KAGGLE_KEY"):
        return True
    kaggle_dir = Path(os.environ.get("KAGGLE_CONFIG_DIR", Path.home() / ".kaggle"))
    return (kaggle_dir / "kaggle.json").exists() or (kaggle_dir / "access_token").exists()


def fetch_crop_csv(force: bool = False) -> Path:
    target = config.CROP_CSV
    if target.exists() and not force:
        log.info("Crop CSV already present: %s", target)
        return target

    # .env must be loaded before `import kaggle`: the package authenticates at import time.
    load_dotenv(config.PROJECT_ROOT / ".env")
    if not _has_kaggle_credentials():
        raise FetchError("No Kaggle credentials found.\n" + MANUAL_CROP_STEPS)

    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        import kaggle  # noqa: PLC0415  (import here so missing creds don't break other steps)

        log.info("Downloading %s from Kaggle", config.KAGGLE_DATASET)
        kaggle.api.dataset_download_files(
            config.KAGGLE_DATASET, path=str(target.parent), unzip=True, quiet=True
        )
    except Exception as exc:  # the kaggle client raises a variety of exception types
        raise FetchError(f"Kaggle download failed: {exc}\n" + MANUAL_CROP_STEPS) from exc

    if not target.exists():
        found = sorted(p.name for p in target.parent.iterdir())
        raise FetchError(
            f"Kaggle download finished but {target.name} is missing. Found: {found}\n"
            + MANUAL_CROP_STEPS
        )
    log.info("Saved %s", target)
    return target


def fetch_boundaries(simplified: bool = False, force: bool = False) -> list[Path]:
    """Download ADM1/ADM2 GeoJSON via the geoBoundaries API.

    The API returns the current snapshot URL, so we do not hard-code it. The API
    metadata (boundary year, source, build date) is saved next to each file for
    provenance.
    """
    paths = []
    for level in config.BOUNDARY_LEVELS:
        target = config.boundary_path(level)
        if target.exists() and not force:
            log.info("Boundary file already present: %s", target)
            paths.append(target)
            continue

        target.parent.mkdir(parents=True, exist_ok=True)
        api_url = config.GEOBOUNDARIES_API.format(level=level)
        try:
            meta = requests.get(api_url, timeout=60).json()
            url = meta["simplifiedGeometryGeoJSON" if simplified else "gjDownloadURL"]
            log.info("Downloading %s boundaries (%s)", level, "simplified" if simplified else "full")
            tmp = target.with_suffix(".part")
            with requests.get(url, stream=True, timeout=300) as resp:
                resp.raise_for_status()
                with tmp.open("wb") as fh:
                    for chunk in resp.iter_content(chunk_size=1 << 20):
                        fh.write(chunk)
            tmp.replace(target)  # only a complete download gets the real name
        except (requests.RequestException, KeyError, ValueError) as exc:
            raise FetchError(
                f"Could not download {level} boundaries from {api_url}: {exc}\n"
                f"Download it by hand from https://www.geoboundaries.org/countryDownloads.html "
                f"(India, {level}) and save it as {target}"
            ) from exc

        meta["_downloaded_variant"] = "simplified" if simplified else "full"
        config.boundary_meta_path(level).write_text(json.dumps(meta, indent=2))
        log.info("Saved %s (%.1f MB)", target, target.stat().st_size / 1e6)
        paths.append(target)
    return paths
