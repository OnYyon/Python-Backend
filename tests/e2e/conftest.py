import os
from collections.abc import AsyncIterator

import pytest
from httpx2 import AsyncClient


@pytest.fixture
async def api() -> AsyncIterator[AsyncClient]:
    url = os.getenv("E2E_URL")
    if not url:
        pytest.skip("Set E2E_URL to a disposable demo server")
    async with AsyncClient(base_url=url + "/api/v1/", trust_env=False) as client:
        yield client
