import asyncio
from uuid import uuid4

from httpx2 import AsyncClient


async def test_mock_checker(api: AsyncClient, submission: str) -> None:
    path = submission + "/checks"
    response = await api.post(path + "/code", headers={"Idempotency-Key": str(uuid4())})
    assert response.status_code == 202, response.text
    for _ in range(40):
        check = (await api.get(path)).json()[0]
        if check["status"] in ("PASSED", "FAILED"):
            break
        await asyncio.sleep(1)
    assert check["id"] == response.json()["id"]
    assert check["status"] == "PASSED", check
    assert check["result"]["mock"] is True
    assert (await api.get(submission)).json()["status"] == "CHECKED"
