"""Job hang ngay: cao lai bai, roi upload phan thay doi."""
import os

from dotenv import load_dotenv
from google import genai

import scraper
import uploader


def main():
    load_dotenv()
    key = os.getenv("GEMINI_API_KEY") or os.getenv("API_KEY")
    client = genai.Client(api_key=key)
    scraper.main()
    uploader.sync(client, uploader.get_store(client))


if __name__ == "__main__":
    main()
