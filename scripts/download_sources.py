"""Download the Census 2021 and deprivation files into data/raw: uv run scripts/download_sources.py

Files that already exist are kept. The LFB files and the Borough Profiles are not downloaded here,
see "Source files" in README.md.
"""
import io
import urllib.request
import zipfile
from pathlib import Path

DATA = Path(__file__).resolve().parents[1] / "data/raw"
CENSUS = "https://www.nomisweb.co.uk/output/census/2021/census2021-{}.zip"
# From https://www.gov.uk/government/statistics/english-indices-of-deprivation-2025, "File 10"
IMD = ("https://assets.publishing.service.gov.uk/media/6917412ebc34c86ce4e6e7fc/"
       "File_10_-_IoD2025_Local_Authority_District_Summaries__lower-tier__v2.xlsx")


def download(url: str) -> bytes:
    with urllib.request.urlopen(url, timeout=120) as response:
        return response.read()


def save(target: Path, get_content) -> None:
    if target.is_file():
        print(f"kept        {target.relative_to(DATA)}")
        return
    content = get_content()
    target.parent.mkdir(parents=True, exist_ok=True)
    target.write_bytes(content)
    print(f"downloaded  {target.relative_to(DATA)}")


def main() -> None:
    for table in ("ts001", "ts011", "ts045", "ts054"):
        name = f"census2021-{table}-ltla.csv"  # the zip also has files for other area types
        save(DATA / "census2021" / table / name,
             lambda: zipfile.ZipFile(io.BytesIO(download(CENSUS.format(table)))).read(name))
    save(DATA / "imd2025/File_10_IoD2025_LAD_Summaries_lower-tier_v2.xlsx", lambda: download(IMD))


if __name__ == "__main__":
    main()
