import time
import uuid
from pathlib import Path

from qdrant_client.models import PointStruct

from app.config import setting
from app.embedding.encoder import EmbeddingEncoder
from app.ingestion.chunker import TextChunker
from app.ingestion.cleaner import clean_text
from app.ingestion.parser import parse_file
from app.logging import get_logger, setup_logging
from app.vectorstore.qdrant_store import QdrantStore

setup_logging()
logger = get_logger(__name__)


def ingest(rebuild: bool = False):
    encoder = EmbeddingEncoder(setting.MODEL_NAME)
    chunker = TextChunker(setting.CHUNK_SIZE, setting.CHUNK_OVERLAP)
    store = QdrantStore(
        collection_name=setting.COLLECTION_NAME,
        dimension=setting.VECTOR_SIZE,
        path=setting.QDRANT_PATH,
    )
    if rebuild:
        store.delete_collection()
    store.create_collection()
    raw_dir = Path("data/raw")
    files = sorted(
        p for p in raw_dir.rglob("*") if p.is_file() and p.suffix.lower() in {".pdf", ".md", ".markdown", ".txt", '.mdx'})
    start_time = time.perf_counter()
    file_count = len(files)
    success_files = []
    fail_files = []
    chunk_count = 0
    for file in files:
        chunks = []
        points = []
        is_pdf = file.suffix.lower() == '.pdf'
        try:
            pages = parse_file(str(file))
            doc_path = file.relative_to(raw_dir).as_posix()
            for page in pages:
                cleaned = clean_text(page['text'], merge_line=is_pdf)
                if not cleaned:
                    continue
                chunk = chunker.split_text(cleaned, source=page['source'], page=page['page'])
                chunks += chunk
                if not chunk:
                    continue
            chunk_count += len(chunks)
            for start in range(0, len(chunks), setting.BATCH_SIZE):
                batch_chunks = chunks[start: start + setting.BATCH_SIZE]
                vector = encoder.encode_batch([ck.get('text', '') for ck in batch_chunks], setting.BATCH_SIZE)
                points.extend(PointStruct(
                    id=str(uuid.uuid5(uuid.NAMESPACE_URL, f"{doc_path}::{c['page']}::{c['chunk_index']}")),
                    vector=v.tolist(),
                    payload={
                        'text': c['text'],
                        'source': c['source'],
                        'page': c['page'],
                        'chunk_index': c['chunk_index'],
                        'doc_path': doc_path,
                        'file_type': file.suffix.lower().lstrip('.')
                    }
                ) for v, c in zip(vector, batch_chunks)
                              )
            if points:
                store.delete_by_doc_path(
                    doc_path=doc_path
                )
                store.add_points(points)
            success_files.append({'file': file.name})
        except Exception as e:
            fail_files.append({'file': file.name, 'error': str(e)})
            continue
    elapsed = time.perf_counter() - start_time
    logger.info(f"文件总数：{file_count}")
    logger.info(f"成功数：{len(success_files)}")
    logger.info(f"失败：{fail_files}")
    logger.info(f"chunk总数：{chunk_count}")
    logger.info(f"向量总数：{store.client.count(setting.COLLECTION_NAME).count}")
    logger.info(f"总耗时秒数：{elapsed}")
    store.close()


if __name__ == '__main__':
    ingest()
