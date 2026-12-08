"""Example: Solve Friendly Captcha through your own proxy.

What it does:
    This example shows how to solve Friendly Captcha v1 or v2 through your own proxy. It uses FriendlyCaptchaTask and AsyncCaptchaClient.solve(), returning a token.

How it works:
    STEP-01 - Configure AsyncCaptchaClient with the API key.
    STEP-02 - Provide websiteURL, websiteKey, version, and any widget script URLs, plus proxy settings.
    STEP-03 - Create FriendlyCaptchaTask and pass it to await solver.solve(), which creates and polls the task.
    STEP-04 - Print the token; applying and verifying it are target-specific.

Prerequisites:
    Set the CAPTCHA_API_KEY environment variable.
    Replace websiteURL and websiteKey with values from your target page.
    Match version to the widget; pass moduleScript/nomoduleScript only if needed.
    Before opening the target page, block its widget script or SDK initialization.
    Replace the proxy placeholders with your own proxy settings.
"""

import asyncio
import os
import sys

try:
    from dotenv import load_dotenv
except ModuleNotFoundError as exc:
    if exc.name != "dotenv":
        raise
    load_dotenv = None

repo_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.realpath(__file__))))
sys.path.append(repo_root)
if load_dotenv is not None:
    load_dotenv(os.path.join(repo_root, ".env"))

from captcha_solver_api import AsyncCaptchaClient
from captcha_solver_api.tasks import FriendlyCaptchaTask

# STEP-01: Configure AsyncCaptchaClient with the API key.
api_key = os.getenv("CAPTCHA_API_KEY", "YOUR_API_KEY")


async def main():
    async with AsyncCaptchaClient(api_key) as solver:
        try:
            # STEP-02: Provide page parameters and proxy settings.
            # STEP-03: Create the task and pass it to await solver.solve().
            result = await solver.solve(
                FriendlyCaptchaTask(
                    websiteURL="https://example.com/login",  # Full URL of the page with the widget
                    websiteKey="YOUR_WEBSITE_KEY",  # data-sitekey from the target page
                    # Proxy connection used by the service; replace every placeholder.
                    proxyType="http",  # http, socks4, or socks5
                    proxyAddress="1.2.3.4",  # Proxy IP address
                    proxyPort=8080,  # Proxy port
                    proxyLogin="user",  # Optional proxy login
                    proxyPassword="password",  # Optional proxy password
                    version="v2",  # "v1" (API default) or "v2"; match the target widget.
                    # Optional script URLs from the page; omit unused fields:
                    # moduleScript="https://cdn.example.com/widget.module.min.js",
                    # nomoduleScript="https://cdn.example.com/widget.js",
                )
            )
            # STEP-04: Print the token; applying and verifying it are target-specific.
            print("result: " + str(result))
        # Handle errors raised while solving the CAPTCHA.
        except Exception as e:
            sys.exit(e)


asyncio.run(main())
