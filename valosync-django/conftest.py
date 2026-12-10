"""pytest 全局配置。

1. 先按 DJANGO_ENV 加载 .env.<env>（默认 dev），再交给 pytest-django。
2. 测试直接使用已初始化的 valosync_dev 库（表和种子数据都由 SQL 建好，项目没有 migrations），
   每个用例在事务里执行、结束回滚，不会污染数据；也因此不需要给 valosync 用户 CREATEDB 权限。
   为防误伤，只允许在库名以 _dev 结尾时运行。
3. 提供 api(username) 夹具：用真实 JWT（含 gid/cid 声明）调用接口，走完整的中间件链。
"""

import pytest

from config.env import bootstrap_env

bootstrap_env()


@pytest.fixture(scope="session")
def django_db_setup():
    from django.conf import settings

    name = settings.DATABASES["default"]["NAME"] or ""
    if not name.endswith("_dev"):
        pytest.exit(f"测试只允许在 *_dev 库上运行，当前为 {name!r}", returncode=2)
    # 不创建 test_ 库，直接复用 dev 库（用例在事务中执行并回滚）


@pytest.fixture
def api(db):
    """api("a_admin", company=3) -> 带登录态与可选 X-Company-ID 的 django.test.Client。"""
    from django.test import Client

    from apps.auth.utils.auth_utils import build_token_response
    from apps.system.users.models import User

    def _make(username: str, company=None):
        user = User.objects.get(username=username, is_deleted=0)
        token = build_token_response(user)["accessToken"]
        headers = {"HTTP_AUTHORIZATION": f"Bearer {token}", "HTTP_HOST": "localhost"}
        if company is not None:
            headers["HTTP_X_COMPANY_ID"] = str(company)
        return Client(**headers)

    return _make


@pytest.fixture
def client():
    from django.test import Client

    return Client(HTTP_HOST="localhost")
