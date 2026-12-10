"""导出 OpenAPI 3 接口描述（前端类型生成 / 联调 / CI 校验用）。

    python manage.py export_openapi                 # 写 openapi/openapi.json
    python manage.py export_openapi --yaml          # 同时写 openapi/openapi.yaml
    python manage.py export_openapi --check         # CI：有任何文档警告，或仓库里的文件已过期 → 失败
    python manage.py export_openapi -o /tmp/x.json  # 指定输出

底层调用 drf-spectacular 的 spectacular 命令（并做 OpenAPI 3 规范校验）。
"""

from __future__ import annotations

import tempfile
from pathlib import Path

from django.conf import settings
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError

DEFAULT_OUTPUT = Path(settings.BASE_DIR) / "openapi" / "openapi.json"


def _generate(fmt: str, *, fail_on_warn: bool) -> str:
    try:
        from drf_spectacular.drainage import GENERATOR_STATS

        GENERATOR_STATS.reset()  # 同一进程里之前生成过的告警不计入本次
    except Exception:  # pragma: no cover - 版本差异
        pass

    with tempfile.TemporaryDirectory() as tmp:
        target = Path(tmp) / f"schema.{'json' if fmt == 'openapi-json' else 'yaml'}"
        call_command(
            "spectacular",
            file=str(target),
            format=fmt,
            validate=True,
            fail_on_warn=fail_on_warn,
        )
        text = target.read_text(encoding="utf-8")
    return text if text.endswith("\n") else text + "\n"


class Command(BaseCommand):
    help = "导出 OpenAPI 3 接口描述到 openapi/openapi.json（--check 用于 CI）"

    def add_arguments(self, parser):
        parser.add_argument("-o", "--output", default=str(DEFAULT_OUTPUT), help="JSON 输出路径")
        parser.add_argument("--yaml", action="store_true", help="同时输出同名 .yaml")
        parser.add_argument(
            "--check",
            action="store_true",
            help="不写文件：有文档警告或输出文件与当前代码不一致时返回非 0",
        )

    def handle(self, *args, **options):
        output = Path(options["output"]).resolve()
        check = options["check"]

        try:
            json_text = _generate("openapi-json", fail_on_warn=check)
            yaml_text = _generate("openapi", fail_on_warn=check) if options["yaml"] else None
        except CommandError as exc:
            raise CommandError(f"接口文档存在告警（见上方 Warning/Error 明细）：{exc}") from exc

        outputs = [(output, json_text)]
        if yaml_text is not None:
            outputs.append((output.with_suffix(".yaml"), yaml_text))

        if check:
            stale = [
                str(path)
                for path, text in outputs
                if not path.exists() or path.read_text(encoding="utf-8") != text
            ]
            if stale:
                raise CommandError(
                    "接口描述已过期，请运行 python manage.py export_openapi 并提交：\n  "
                    + "\n  ".join(stale)
                )
            self.stdout.write(self.style.SUCCESS("OpenAPI 无告警，且与代码一致"))
            return

        for path, text in outputs:
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_text(text, encoding="utf-8")
            self.stdout.write(self.style.SUCCESS(f"已写入 {path}（{len(text) // 1024} KB）"))
