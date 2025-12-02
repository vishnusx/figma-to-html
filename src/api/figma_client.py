import requests
import time
from utils.logger import log

class FigmaClient:
    BASE_URL = "https://api.figma.com/v1"

    def __init__(self, api_key: str, file_key: str):
        self.api_key = api_key
        self.file_key = file_key
        self.headers = {"X-Figma-Token": self.api_key}

    def _request(self, url):
        retries = 1
        for attempt in range(retries):
            response = requests.get(url, headers=self.headers)

            if response.status_code == 429:
                wait = int(response.headers.get("Retry-After", 1))
                log(f"⚠ 429 Too Many Requests → waiting {wait} seconds...")
                time.sleep(2)
                continue

            response.raise_for_status()
            return response.json()

        raise Exception("❌ Figma API rate limit exceeded even after retries.")

    def get_file(self):
        url = f"{self.BASE_URL}/files/{self.file_key}"
        log(f"Fetching Figma file from {url}")
        return self._request(url)

    def get_image(self, node_id: str):
        url = f"{self.BASE_URL}/images/{self.file_key}?ids={node_id}&format=png"
        return self._request(url)
