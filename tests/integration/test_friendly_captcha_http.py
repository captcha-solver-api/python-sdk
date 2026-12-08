"""Friendly Captcha request/response and credential masking over local HTTP."""

import logging

import pytest

from captcha_solver_api import ApiError, AsyncCaptchaClient, CaptchaClient, __version__
from captcha_solver_api.tasks import FriendlyCaptchaTask

API_KEY = "review-api-secret"
TASK_FIELDS = {
    "websiteURL": "https://example.com/login",
    "websiteKey": "site-key",
    "version": "v2",
    "moduleScript": "https://example.com/widget.module.min.js",
    "nomoduleScript": "https://example.com/widget.js",
    "proxyType": "http",
    "proxyAddress": "proxy.example.com",
    "proxyPort": 8080,
    "proxyLogin": "review-proxy-user",
    "proxyPassword": "review-proxy-password",
}


@pytest.fixture(autouse=True)
def real_log_handlers(monkeypatch):
    # Existing debug tests replace shared logger.handle with mocks.
    for name in ("CaptchaClient", "AsyncCaptchaClient"):
        logger = logging.getLogger(f"captcha_solver_api.{name}")
        monkeypatch.setattr(logger, "handle", logging.Logger.handle.__get__(logger, logging.Logger))


def prepare_server(api_server, failure):
    api_server.response = (
        {
            "errorId": 1,
            "errorCode": "ERROR_ZERO_BALANCE",
            "errorDescription": "Insufficient balance",
        }
        if failure
        else {"errorId": 0, "taskId": 110}
    )


def assert_request_and_logging(api_server, caplog):
    request = api_server.requests[0]
    assert request["path"] == "/createTask"
    assert request["headers"]["X-SDK"] == f"python-sdk/{__version__}"
    assert request["json"] == {
        "clientKey": API_KEY,
        "languagePool": "en",
        "task": {"type": "FriendlyCaptchaTask", **TASK_FIELDS},
    }
    output = caplog.text
    assert "REQUEST (POST" in output
    assert "[MASKED]" in output
    for secret in (
        API_KEY,
        TASK_FIELDS["proxyAddress"],
        TASK_FIELDS["proxyLogin"],
        TASK_FIELDS["proxyPassword"],
    ):
        assert secret not in output


@pytest.mark.parametrize("failure", [False, True])
def test_sync_friendly_captcha_http_and_logging(api_server, caplog, failure):
    prepare_server(api_server, failure)
    caplog.set_level(logging.DEBUG, logger="captcha_solver_api")
    with CaptchaClient(API_KEY, base_url=api_server.url) as client:
        if failure:
            with pytest.raises(ApiError):
                client.create_task(FriendlyCaptchaTask(**TASK_FIELDS), language_pool="en")
        else:
            assert client.create_task(FriendlyCaptchaTask(**TASK_FIELDS), language_pool="en") == 110
            api_server.response = {
                "errorId": 0,
                "status": "ready",
                "solution": {"token": "test-token"},
            }
            assert client.get_task_result(110)["solution"] == {"token": "test-token"}

    assert_request_and_logging(api_server, caplog)


@pytest.mark.parametrize("failure", [False, True])
async def test_async_friendly_captcha_http_and_logging(api_server, caplog, failure):
    prepare_server(api_server, failure)
    caplog.set_level(logging.DEBUG, logger="captcha_solver_api")
    async with AsyncCaptchaClient(API_KEY, base_url=api_server.url) as client:
        if failure:
            with pytest.raises(ApiError):
                await client.create_task(FriendlyCaptchaTask(**TASK_FIELDS), language_pool="en")
        else:
            assert (
                await client.create_task(FriendlyCaptchaTask(**TASK_FIELDS), language_pool="en")
                == 110
            )
            api_server.response = {
                "errorId": 0,
                "status": "ready",
                "solution": {"token": "test-token"},
            }
            assert (await client.get_task_result(110))["solution"] == {"token": "test-token"}

    assert_request_and_logging(api_server, caplog)
