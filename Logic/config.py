"""
Filmlens configuration file.

For open-source versions, all sensitive endpoints are read from environment
variables or a local ``config_local.py`` (gitignored). Copy
``config_local.example.py`` to ``config_local.py`` and fill in your own
values before building.
"""

import os

# Backend API
API_BASE_URL = os.environ.get(
    "FILMLENS_API_BASE",
    "https://api.example.com",
)

API_PRO_STATUS = f"{API_BASE_URL}/your-pro-endpoint"
API_PRO_UUID_UPDATE = f"{API_BASE_URL}/your-uuid-update-endpoint"
API_PRO_PLAN = f"{API_BASE_URL}/your-plan-endpoint"
API_VERSION_CHECK = f"{API_BASE_URL}/getVersion"
API_LOGIN = f"{API_BASE_URL}/login"
API_SIGNUP = f"{API_BASE_URL}/signup"
API_DELETE_ACCOUNT = f"{API_BASE_URL}/deleteaccount"

# Network connectivity check target
API_CONNECTIVITY_HOST = os.environ.get(
    "FILMLENS_API_HOST",
    "api.example.com",
)
API_CONNECTIVITY_PORT = 443

# Frontend web pages
WEB_BASE_URL = os.environ.get(
    "FILMLENS_WEB_BASE",
    "https://www.example.com",
)

WEB_PRIVACY_URL = f"{WEB_BASE_URL}/index.html#/pages/privacy/privacy"
WEB_AGREEMENT_URL = f"{WEB_BASE_URL}/index.html#/pages/agreement/agreement"
WEB_LICENSE_URL = f"{WEB_BASE_URL}/index.html#/pages/license/license"
WEB_PAY_URL = f"{WEB_BASE_URL}/index.html#/pages/pay-alipay/pay-alipay"

# Contact information (shown in-app)
CONTACT_EMAIL = os.environ.get(
    "FILMLENS_CONTACT_EMAIL",
    "contact@example.com",
)

# WebDAV default (empty for open-source; users configure their own)
WEBDAV_DEFAULT_ADDR = os.environ.get(
    "FILMLENS_WEBDAV_ADDR",
    "",
)

# 小红书链接（开源版本留空，用户可自行配置）
XHS_URL = os.environ.get(
    "FILMLENS_XHS_URL",
    "",
)
