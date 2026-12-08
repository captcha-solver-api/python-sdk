"""Async solve() tests for Friendly Captcha.
Task serialization is covered in tests/sync/test_friendly_captcha.py.
"""

from unittest.mock import AsyncMock, patch

import pytest

from captcha_solver_api import AsyncCaptchaClient
from captcha_solver_api.tasks import FriendlyCaptchaTask, FriendlyCaptchaTaskProxyless


class TestAsyncFriendlyCaptcha:
    @pytest.mark.parametrize(
        "task_type, proxy",
        [
            (FriendlyCaptchaTaskProxyless, {}),
            (
                FriendlyCaptchaTask,
                {"proxyType": "http", "proxyAddress": "1.2.3.4", "proxyPort": 8080},
            ),
        ],
    )
    @pytest.mark.parametrize("version", ["v1", "v2"])
    async def test_solve(self, task_type, proxy, version):
        task = task_type(
            websiteURL="https://example.com", websiteKey="site-key", version=version, **proxy
        )
        async with AsyncCaptchaClient("test_key", polling_interval=0.1) as client:
            with patch.object(client, "_request", new_callable=AsyncMock) as request:
                request.side_effect = [
                    {"errorId": 0, "taskId": 110},
                    {"errorId": 0, "status": "ready", "solution": {"token": "test-token"}},
                ]
                result = await client.solve(task)

        assert result == {"token": "test-token"}
        request.assert_any_await("createTask", {"clientKey": "test_key", "task": task.to_dict()})
