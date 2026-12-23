"""Upload cac file Markdown len Gemini File Search store."""
import hashlib
import tempfile
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai

STORE_NAME = "support-docs"
MAX_TOKENS = 500
OVERLAP = 50


def get_store(client):
    """Dung lai store cu neu co, chua co thi tao moi."""
    for store in client.file_search_stores.list():
        if store.display_name == STORE_NAME:
            return store
    return client.file_search_stores.create(config={"display_name": STORE_NAME})


def add_url_lines(text, url):
    """Chen lai dong URL sau moi ~1200 ky tu, de chunk nao cung co link trich dan."""
    parts, size = [], 0
    for block in text.split("\n\n"):
        parts.append(block)
        size += len(block)
        if size > 1200:
            parts.append(f"Article URL: {url}")
            size = 0
    return "\n\n".join(parts)


def read_article(path):
    text = path.read_text(encoding="utf-8")
    url = text.split("Article URL: ", 1)[1].split("\n", 1)[0]
    doc_id = url.rstrip("/").split("/")[-1].split("-")[0]  # id so cua bai viet
    digest = hashlib.sha256(text.encode("utf-8")).hexdigest()
    return text, url, doc_id, digest


def estimate_chunks(content):
    """API khong tra ve so chunk nen uoc luong: ~4 ky tu = 1 token."""
    return max(1, -(-(len(content) // 4 - OVERLAP) // (MAX_TOKENS - OVERLAP)))


def upload(client, store, path):
    text, url, doc_id, digest = read_article(path)
    content = add_url_lines(text, url)

    # Upload qua file tam ten chi gom so, tranh loi ky tu dac biet trong ten file
    with tempfile.TemporaryDirectory() as tmp:
        temp_file = Path(tmp) / f"{doc_id}.md"
        temp_file.write_text(content, encoding="utf-8")
        operation = client.file_search_stores.upload_to_file_search_store(
            file=str(temp_file),
            file_search_store_name=store.name,
            config={
                "display_name": doc_id,
                "mime_type": "text/markdown",
                "custom_metadata": [
                    {"key": "url", "string_value": url},
                    {"key": "hash", "string_value": digest},
                ],
                "chunking_config": {
                    "white_space_config": {
                        "max_tokens_per_chunk": MAX_TOKENS,
                        "max_overlap_tokens": OVERLAP,
                    }
                },
            },
        )
        while not operation.done:
            time.sleep(3)
            operation = client.operations.get(operation)

    if operation.error:
        raise RuntimeError(f"{path.name}: {operation.error}")

    return estimate_chunks(content)


def existing_docs(client, store):
    """Doc trang thai tu chinh store: {id bai: (hash, ten document)}."""
    docs = {}
    for doc in client.file_search_stores.documents.list(parent=store.name):
        meta = {m.key: m.string_value for m in doc.custom_metadata or []}
        docs[doc.display_name] = (meta.get("hash"), doc.name)
    return docs


def sync(client, store):
    """Chi upload bai moi hoac bai da sua."""
    docs = existing_docs(client, store)
    added = updated = skipped = chunks = 0
    files = sorted(Path("articles").glob("*.md"))
    for number, path in enumerate(files, 1):
        _, _, doc_id, digest = read_article(path)
        old = docs.get(doc_id)
        if old and old[0] == digest:
            skipped += 1
            continue
        chunks += upload(client, store, path)
        if old:  # upload ban moi xong moi xoa ban cu
            client.file_search_stores.documents.delete(
                name=old[1], config={"force": True})
            updated += 1
        else:
            added += 1
        print(f"[{number}/{len(files)}] {path.name}", flush=True)
    print(f"added={added} updated={updated} skipped={skipped} "
          f"embedded_files={added + updated} estimated_chunks={chunks}")
    total = 0
    for path in files:
        text, url, _, _ = read_article(path)
        total += estimate_chunks(add_url_lines(text, url))
    print(f"store: files={len(files)} estimated_chunks={total}")
