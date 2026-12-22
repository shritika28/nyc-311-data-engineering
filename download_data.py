
import requests
import time

from pathlib import Path


# ----------------------------------
# CONFIGURATION
# ----------------------------------

URL = "https://data.cityofnewyork.us/api/v3/views/erm2-nwe9/export.csv"

OUTPUT_DIR = Path("data/raw")

OUTPUT_FILE = OUTPUT_DIR / "nyc_311_2020_present.csv"

TEMP_FILE = OUTPUT_DIR / "nyc_311_2020_present.csv.part"

CHUNK_SIZE = 1024 * 1024  # 1 MB

MAX_ATTEMPTS = 5


# ----------------------------------
# CREATE OUTPUT DIRECTORY
# ----------------------------------

OUTPUT_DIR.mkdir(parents=True, exist_ok=True)


# ----------------------------------
# DOWNLOAD FUNCTION
# ----------------------------------

def download_dataset():

    if OUTPUT_FILE.exists():
        raise FileExistsError(
            f"{OUTPUT_FILE} already exists. "
            "Rename or remove it before downloading again."
        )

    with requests.Session() as session:

        session.headers.update({
            "User-Agent": "NYC-311-Data-Engineering-Project/1.0"
        })

        for attempt in range(1, MAX_ATTEMPTS + 1):

            print(f"\nDownload attempt {attempt}/{MAX_ATTEMPTS}")

            downloaded_bytes = 0
            last_reported_mb = 0

            try:

                # Make the HTTP request
                with session.get(
                    URL,
                    stream=True,
                    timeout=(30, 300)
                ) as response:

                    response.raise_for_status()

                    content_length = response.headers.get(
                        "Content-Length"
                    )

                    if content_length:
                        size_gb = int(content_length) / (1024 ** 3)

                        print(
                            f"Server-reported file size: {size_gb:.2f} GB"
                        )

                    print("Starting download...")

                    # Write response chunks directly to disk
                    with open(TEMP_FILE, "wb") as file:

                        for chunk in response.iter_content(
                            chunk_size=CHUNK_SIZE
                        ):

                            if not chunk:
                                continue

                            file.write(chunk)

                            downloaded_bytes += len(chunk)

                            # Display progress every 100 MB
                            downloaded_mb = (
                                downloaded_bytes / (1024 ** 2)
                            )

                            if downloaded_mb - last_reported_mb >= 100:

                                print(
                                    f"Downloaded: {downloaded_mb:.1f} MB"
                                )

                                last_reported_mb = downloaded_mb

                if downloaded_bytes == 0:
                    raise RuntimeError("The server returned an empty file.")

                # Rename temporary file after successful download
                TEMP_FILE.replace(OUTPUT_FILE)

                print("\nDownload completed successfully!")

                print(
                    f"Total downloaded: "
                    f"{downloaded_bytes / (1024 ** 3):.2f} GB"
                )

                print(f"Saved to: {OUTPUT_FILE}")

                return

            except requests.RequestException as error:

                print(f"Download failed: {error}")

                # Remove incomplete file before retrying
                if TEMP_FILE.exists():
                    TEMP_FILE.unlink()

                if attempt == MAX_ATTEMPTS:

                    raise RuntimeError(
                        "Download failed after all retry attempts."
                    ) from error

                wait_time = min(5 * (2 ** (attempt - 1)), 60)

                print(f"Retrying in {wait_time} seconds...")

                time.sleep(wait_time)


# ----------------------------------
# MAIN
# ----------------------------------

if __name__ == "__main__":

    download_dataset()
