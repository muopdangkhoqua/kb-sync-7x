"""Hoi thu OptiBot: python ask.py "How do I add a YouTube video?" """
import os
import re
import sys

from dotenv import load_dotenv
from google import genai
from google.genai import errors, types

from uploader import get_store

# Chep nguyen van tu de bai, khong sua
SYSTEM_PROMPT = """You are OptiBot, the customer-support bot for OptiSigns.com.
• Tone: helpful, factual, concise.
• Only answer using the uploaded docs.
• Max 5 bullet points; else link to the doc.
• Cite up to 3 "Article URL:" lines per reply."""


def print_sources(response):
    """In link cua cac doan tai lieu bot that su da doc (toi da 3)."""
    metadata = response.candidates[0].grounding_metadata
    urls = []
    for chunk in (metadata and metadata.grounding_chunks) or []:
        context = chunk.retrieved_context
        match = re.search(r"Article URL: (\S+)", (context and context.text) or "")
        if match and match.group(1) not in urls:
            urls.append(match.group(1))
    print()
    for url in urls[:3]:
        print(f"Article URL: {url}")
    if not urls:
        print("CANH BAO: khong co nguon tu tai lieu, dung tin cau tra loi nay.")


def main():
    load_dotenv()
    client = genai.Client()
    store = get_store(client)
    question = sys.argv[1] if len(sys.argv) > 1 else "How do I add a YouTube video?"
    config = types.GenerateContentConfig(
        system_instruction=SYSTEM_PROMPT,
        tools=[types.Tool(file_search=types.FileSearch(
            file_search_store_names=[store.name]))],
    )
    models = [os.getenv("GEMINI_MODEL"), "gemini-3.5-flash", "gemini-3.6-flash",
              "gemini-2.5-flash", "gemini-3.1-flash-lite"]
    for model in filter(None, models):
        try:
            response = client.models.generate_content(
                model=model, contents=question, config=config)
        except errors.APIError as error:
            print(f"{model}: loi {error.code}, thu model khac...")
            continue
        print(f"Model: {model}\n\n{response.text}")
        print_sources(response)
        return
    sys.exit("Tat ca model deu loi, doi vai phut roi chay lai.")


if __name__ == "__main__":
    main()
