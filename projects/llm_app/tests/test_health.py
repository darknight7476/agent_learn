def test_root(client):
    """根路由存活验证：app 能响应请求"""
    response = client.get("/")
    assert response.status_code == 200


def test_docs(client):
    """Swagger 文档页可达：OpenAPI schema 正常生成"""
    response = client.get("/docs")
    assert response.status_code == 200
