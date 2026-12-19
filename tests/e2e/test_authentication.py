from httpx2 import AsyncClient


async def test_private_courses(api: AsyncClient) -> None:
    assert (await api.get("courses")).status_code == 401
    api.headers["Authorization"] = "Bearer student"
    assert (await api.get("courses")).status_code == 200
