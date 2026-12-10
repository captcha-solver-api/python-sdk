"""Tests for FriendlyCaptchaTaskProxyless / FriendlyCaptchaTask."""

from unittest.mock import patch

import pytest

from captcha_solver_api import CaptchaClient, ValidationError
from captcha_solver_api.tasks import FriendlyCaptchaTask, FriendlyCaptchaTaskProxyless

TASK_TYPES = [
    (FriendlyCaptchaTaskProxyless, {}),
    (FriendlyCaptchaTask, {"proxyType": "http", "proxyAddress": "1.2.3.4", "proxyPort": 8080}),
]
PAGE = {"websiteURL": "https://example.com", "websiteKey": "site-key"}


class TestFriendlyCaptcha:
    @pytest.mark.parametrize("task_type, proxy", TASK_TYPES)
    def test_minimal_to_dict(self, task_type, proxy):
        task = task_type(**PAGE, **proxy)

        assert task.to_dict() == {"type": task_type.type, **PAGE, **proxy}

    @pytest.mark.parametrize("task_type, proxy", TASK_TYPES)
    @pytest.mark.parametrize("version", ["v1", "v2"])
    @pytest.mark.parametrize(
        "scripts",
        [
            {"moduleScript": "https://example.com/widget.module.min.js"},
            {"nomoduleScript": "https://example.com/widget.js"},
            {
                "moduleScript": "https://example.com/widget.module.min.js",
                "nomoduleScript": "https://example.com/widget.js",
            },
        ],
    )
    def test_optional_fields(self, task_type, proxy, version, scripts):
        auth = {"proxyLogin": "user", "proxyPassword": "pass"} if proxy else {}
        task = task_type(**PAGE, **proxy, **auth, version=version, **scripts)

        assert task.to_dict() == {
            "type": task_type.type,
            **PAGE,
            **proxy,
            **auth,
            "version": version,
            **scripts,
        }

    @pytest.mark.parametrize("task_type, proxy", TASK_TYPES)
    @pytest.mark.parametrize("field", ["websiteURL", "websiteKey"])
    def test_missing_required_fields_before_request(self, task_type, proxy, field):
        task = task_type(**{**PAGE, field: ""}, **proxy)
        with CaptchaClient("test_key") as client:
            with patch.object(client, "_request") as request:
                with pytest.raises(ValidationError, match=field):
                    client.create_task(task)
                request.assert_not_called()

    @pytest.mark.parametrize("field", ["proxyType", "proxyAddress", "proxyPort"])
    def test_missing_proxy_fields(self, field):
        proxy = {"proxyType": "http", "proxyAddress": "1.2.3.4", "proxyPort": 8080}
        task = FriendlyCaptchaTask(**PAGE, **{**proxy, field: None})

        with pytest.raises(ValidationError, match=field):
            task.to_dict()

    @pytest.mark.parametrize("task_type, proxy", TASK_TYPES)
    @pytest.mark.parametrize("version", [1, 2, "v3", "", True])
    def test_invalid_version_before_request(self, task_type, proxy, version):
        task = task_type(**PAGE, **proxy, version=version)
        with CaptchaClient("test_key") as client:
            with patch.object(client, "_request") as request:
                with pytest.raises(ValidationError, match="Friendly Captcha version"):
                    client.create_task(task)
                request.assert_not_called()

    @pytest.mark.parametrize("task_type, proxy", TASK_TYPES)
    @pytest.mark.parametrize("version", ["v1", "v2"])
    def test_solve(self, task_type, proxy, version):
        task = task_type(**PAGE, **proxy, version=version)
        with CaptchaClient("test_key", polling_interval=0.1) as client:
            with patch.object(client, "_request") as request:
                request.side_effect = [
                    {"errorId": 0, "taskId": 110},
                    {"errorId": 0, "status": "ready", "solution": {"token": "test-token"}},
                ]
                result = client.solve(task)

        assert result == {"token": "test-token"}
        request.assert_any_call("createTask", {"clientKey": "test_key", "task": task.to_dict()})
