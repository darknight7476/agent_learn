import uuid

import numpy as np
from qdrant_client.models import PointStruct

from app.vectorstore.qdrant_store import QdrantStore


def test_create_is_idempotent():
    store = QdrantStore(collection_name='test', path=':memory:')
    store.create_collection()
    store.create_collection()
    assert store.client.collection_exists('test')


def test_upsert_no_duplicate():
    store = QdrantStore(collection_name='test', path=':memory:')
    store.create_collection()
    rng = np.random.default_rng(42)
    point = [
        PointStruct(id=str(uuid.uuid4()), vector=rng.random(512).tolist(), payload={'text': 'Python 是一种编程语言'}),
        PointStruct(id=str(uuid.uuid4()), vector=rng.random(512).tolist(), payload={'text': '机器学习是很有效的方法'}),
        PointStruct(id=str(uuid.uuid4()), vector=rng.random(512).tolist(), payload={'text': '大模型可能取代人类'}),
        ]
    store.add_points(point)
    point[0].payload = {'text': '语文比数学难'}
    store.add_points(point)
    assert store.client.count('test').count == 3
    assert store.client.retrieve(
        collection_name='test',
        ids=[point[0].id],
        with_payload=True,
        with_vectors=False
    )[0].payload == {'text': '语文比数学难'}


def test_delete_is_idempotent():
    store = QdrantStore(collection_name='test', path=':memory:')
    store.create_collection()
    store.delete_collection()
    assert store.client.collection_exists('test') is False
    store.delete_collection()

def test_scroll_all():
    store = QdrantStore(collection_name='test', path=':memory:')
    store.create_collection()
    rng = np.random.default_rng(42)
    point = [
        PointStruct(id=str(uuid.uuid4()), vector=rng.random(512).tolist(), payload={'text': 'Python 是一种编程语言'}),
        PointStruct(id=str(uuid.uuid4()), vector=rng.random(512).tolist(), payload={'text': '机器学习是很有效的方法'}),
        PointStruct(id=str(uuid.uuid4()), vector=rng.random(512).tolist(), payload={'text': '大模型可能取代人类'}),
    ]
    store.add_points(point)
    res = store.scroll_all()
    assert len(res) == 3