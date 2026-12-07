import requests
import json
import time
import hashlib

from bs4 import BeautifulSoup
from pathlib import Path
from datetime import datetime
from urllib.parse import urljoin

class UzobmenCollector:

    def __init__(self):

        self.base_url = "https://uzobmen.com/"

        self.map_url = urljoin(
            self.base_url,
            "uz/map/"
        )

        self.session = requests.Session()

        self.now = datetime.now()

        self.project_root = (
            Path(__file__).resolve().parents[2]
        )

        self.output_dir = (
            self.project_root
            / "data"
            / "bronze"
            / "uzobmen"
            / f"{self.now:%Y}"
            / f"{self.now:%m}"
            / f"{self.now:%Y%m%d_%H%M%S}"
        )

        self.output_dir.mkdir(
            parents=True,
            exist_ok=True
        )

    def get_config(self):

        response = self.session.get(
            self.map_url,
            timeout=60
        )

        response.raise_for_status()

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        config_tag = soup.find(
            "script",
            id="map-cfg"
        )

        if config_tag is None:
            raise ValueError("map-cfg topilmadi")

        config = json.loads(config_tag.string)

        return config

    def download_points(self, config):

        json_url = urljoin(
            self.base_url,
            config["points"]
        )

        response = self.session.get(
            json_url,
            timeout=60
        )

        response.raise_for_status()

        data = response.json()

        if not data.get("banks") or not data.get("pts"):
            raise ValueError("Dataset bo'sh yoki noto'g'ri")

        file_path = self.output_dir / "points.json"

        file_path.write_bytes(response.content)

        print("Organizations:", len(data["banks"]))

        print("Points:", len(data["pts"]))

        return data

    def get_category(self, organization_id):

        if organization_id.startswith("ins-"):
            return "insurance"

        elif organization_id.startswith("tr-"):
            return "transfer"

        elif organization_id.startswith("car-"):
            return "dealer"

        else:
            return "bank"


    def download_details(self, data):

        success = 0
        failed = []

        for organization in data["banks"]:

            org_id, name, mark, color, file = organization

            category = self.get_category(org_id)

            try:

                json_url = urljoin(
                    self.base_url,
                    file
                )

                response = self.session.get(
                    json_url,
                    timeout=60
                )

                response.raise_for_status()

                details = response.json()

                if not isinstance(details, dict) or not details:
                    raise ValueError("Invalid JSON structure")

                output_dir = self.output_dir / category

                output_dir.mkdir(
                    parents=True,
                    exist_ok=True
                )

                file_path = output_dir / f"{org_id}.json"

                file_path.write_bytes(response.content)

                success += 1

                print(
                    f"[SUCCESS] {org_id} | {category}" 
                )

            except (
                requests.RequestException,
                ValueError,
                OSError
            ) as error:

                failed.append({
                    "organization_id": org_id,
                    "error": str(error)
                })

                print(f"[ERROR] {org_id}: {error}")

            finally:
                time.sleep(3)

        return success, failed

    def run(self):

        try:

            config = self.get_config()

            config_path = self.output_dir / "map_config.json"

            config_path.write_text(
                json.dumps(
                    config,
                    indent=4,
                    ensure_ascii=False
                ),
                encoding="utf-8"
            )

            data = self.download_points(config)

            success, failed = self.download_details(data)

            metadata = {
                "source": self.map_url,
                "scraped_at": self.now.isoformat(),
                "organizations": len(data["banks"]),
                "geographic_points": len(data["pts"]),
                "downloaded": success,
                "failed": failed,
                "status": "COMPLETE" if not failed else "PARTIAL"
            }

            metadata_path = self.output_dir / "metadata.json"

            metadata_path.write_text(
                json.dumps(
                    metadata,
                    indent=4,
                    ensure_ascii=False
                ),
                encoding="utf-8"
            )

            print("\nDownload completed")
            print("Success:", success)
            print("Failed:", len(failed))
            print("Status:", metadata["status"])

            if failed:
                raise RuntimeError("Snapshot incomplete")

        finally:
            self.session.close()
