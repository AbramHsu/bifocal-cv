#!/usr/bin/env python3
"""Manual real-LLM smoke test for opresume.

This is not part of pytest. It drives a **running** backend through the whole
pipeline with the files in ``examples/`` and therefore makes real model calls
that cost money, so it refuses to start unless ``--yes`` is passed.

Usage::

    # start the backend first (from backend/)
    .venv/Scripts/python -m uvicorn app.main:app --reload
    # then, from the repo root:
    python scripts/smoke_real_llm.py --yes

The script reads ``LLM_*`` from the repo-root ``.env`` only to report which
model is configured. It never sends credentials anywhere: the backend owns the
actual LLM configuration, and this script only talks to the backend.
"""

from __future__ import annotations

import argparse
import json
import os
import sys
import tempfile
import urllib.error
import urllib.request
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULT_BASE_URL = "http://127.0.0.1:8000"
EXAMPLES = REPO_ROOT / "examples"


class HttpStatusError(RuntimeError):
    """The backend answered with a non-2xx status and an error envelope."""

    def __init__(self, status: int, code: str, message: str) -> None:
        super().__init__(f"HTTP {status}: {message}")
        self.status = status
        self.code = code
        self.message = message


def _read_dotenv(path: Path) -> dict[str, str]:
    """Minimal .env reader: KEY=VALUE lines, optional quotes, no expansion."""
    values: dict[str, str] = {}
    if not path.is_file():
        return values
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, _, value = line.partition("=")
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key:
            values[key] = value
    return values


class Backend:
    def __init__(self, base_url: str) -> None:
        self.base_url = base_url.rstrip("/")

    def _open(
        self, method: str, path: str, payload: dict | None = None
    ) -> tuple[bytes, dict[str, str]]:
        data = None
        headers = {"Accept": "application/json"}
        if payload is not None:
            data = json.dumps(payload, ensure_ascii=False).encode("utf-8")
            headers["Content-Type"] = "application/json"

        request = urllib.request.Request(
            f"{self.base_url}{path}", data=data, headers=headers, method=method
        )
        try:
            with urllib.request.urlopen(request, timeout=300) as response:
                return response.read(), {k.lower(): v for k, v in response.headers.items()}
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", "replace")
            code, message = "", raw
            try:
                error = (json.loads(raw) or {}).get("error") or {}
                code = error.get("code") or ""
                message = error.get("message") or raw
            except (json.JSONDecodeError, AttributeError):
                pass
            raise HttpStatusError(exc.code, code, message) from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(
                f"无法连接后端 {self.base_url}（{exc.reason}）。"
                "请先在 backend/ 运行 uvicorn。"
            ) from exc

    def get_json(self, path: str) -> dict:
        raw, _ = self._open("GET", path)
        return json.loads(raw) if raw else {}

    def post_json(self, path: str, payload: dict | None = None) -> dict:
        raw, _ = self._open("POST", path, payload if payload is not None else {})
        return json.loads(raw) if raw else {}

    def get_bytes(self, path: str) -> tuple[bytes, dict[str, str]]:
        return self._open("GET", path)


def _report_status(label: str, detail: dict) -> dict:
    print(f"{label} → 状态：{detail.get('status')}")
    return detail


def _write_export(
    backend: Backend, sid: str, fmt: str, out_dir: Path
) -> Path | None:
    try:
        data, _ = backend.get_bytes(f"/api/sessions/{sid}/export?format={fmt}")
    except HttpStatusError as exc:
        if exc.code == "pdf_unavailable":
            print(
                "PDF 不可用："
                f"{exc.message}。可改用打印页："
                f"{backend.base_url}/api/sessions/{sid}/resume/print"
            )
            return None
        raise
    path = out_dir / f"opresume-smoke.{fmt}"
    path.write_bytes(data)
    print(f"已导出 {fmt.upper()}：{path}")
    return path


def run(args: argparse.Namespace) -> int:
    dotenv_path = REPO_ROOT / ".env"
    dotenv = _read_dotenv(dotenv_path)

    def setting(name: str) -> str:
        return dotenv.get(name) or os.environ.get(name, "")

    env_model = setting("LLM_MODEL") or "（.env 未配置 LLM_MODEL）"
    print("== opresume 真实模型冒烟 ==")
    print(f".env：{dotenv_path if dotenv_path.is_file() else '（未找到）'}")
    print(f"LLM_MODEL：{env_model}")
    print(f"LLM_BASE_URL：{setting('LLM_BASE_URL') or '（未配置）'}")
    print(f"LLM_API_KEY：{'已配置' if setting('LLM_API_KEY') else '未配置'}")
    print(f"后端：{args.base_url}")

    if not args.yes:
        print()
        print("未执行：真实模型调用会产生费用。确认后请加 --yes 重新运行。")
        return 2

    resume_text = (EXAMPLES / "sample-resume.txt").read_text(encoding="utf-8")
    jd_text = (EXAMPLES / "sample-jd.txt").read_text(encoding="utf-8")

    backend = Backend(args.base_url)
    health = backend.get_json("/api/health")
    print(f"健康检查：{health}")

    try:
        effective = backend.get_json("/api/settings/llm")
        print(
            "后端生效模型："
            f"{effective.get('model') or env_model}"
            f"（API key：{'已配置' if effective.get('api_key_set') else '未配置'}）"
        )
    except HttpStatusError as exc:
        print(f"读取后端 LLM 设置失败（{exc.message}），继续使用 .env 中的模型信息。")

    print()
    detail = backend.post_json("/api/sessions", {"title": "真实模型冒烟"})
    sid = detail["id"]
    print(f"创建会话：{sid} · 状态：{detail.get('status')}")

    detail = _report_status(
        "解析简历", backend.post_json(f"/api/sessions/{sid}/resume-text", {"text": resume_text})
    )
    detail = _report_status(
        "解析 JD", backend.post_json(f"/api/sessions/{sid}/jd", {"text": jd_text})
    )
    detail = _report_status(
        "保存背景（留空）", backend.post_json(f"/api/sessions/{sid}/context", {"text": ""})
    )
    detail = _report_status("匹配分析", backend.post_json(f"/api/sessions/{sid}/analyze"))

    report = detail.get("report") or {}
    screening = report.get("screening") or {}
    competitiveness = report.get("competitiveness") or {}
    print(
        "分数："
        f"过筛概率 {screening.get('score')}（{screening.get('verdict')}）；"
        f"面试竞争力 {competitiveness.get('score')}（{competitiveness.get('verdict')}）"
    )
    for gap in report.get("gaps") or []:
        print(f"  缺口：{gap.get('requirement')} · {gap.get('severity')}")

    detail = _report_status(
        "提交补充（不填）",
        backend.post_json(f"/api/sessions/{sid}/supplements", {"items": []}),
    )
    detail = _report_status("改写简历", backend.post_json(f"/api/sessions/{sid}/rewrite"))
    detail = _report_status("事实核对", backend.post_json(f"/api/sessions/{sid}/fact-check"))

    fact_check = detail.get("fact_check") or {}
    summary = fact_check.get("summary") or {}
    print(f"事实核对汇总：{summary}")
    try:
        unsupported = int(summary.get("unsupported") or 0)
    except (TypeError, ValueError):
        unsupported = 0
    if unsupported > 0:
        backend.post_json(f"/api/sessions/{sid}/fact-check/acknowledge")
        print("无依据条目：已按要求记录为知情确认。")

    out_dir = args.output_dir or Path(tempfile.mkdtemp(prefix="opresume-smoke-"))
    out_dir.mkdir(parents=True, exist_ok=True)
    docx_path = _write_export(backend, sid, "docx", out_dir)
    pdf_path = _write_export(backend, sid, "pdf", out_dir)

    detail = _report_status(
        "面试准备", backend.post_json(f"/api/sessions/{sid}/interview-prep")
    )

    print()
    print(f"最终状态：{detail.get('status')}（期望 prepped）")
    print(f"DOCX：{docx_path or '未生成'}")
    print(f"PDF：{pdf_path or '未生成（见上方提示）'}")
    return 0 if detail.get("status") == "prepped" else 1


def main(argv: list[str] | None = None) -> int:
    if hasattr(sys.stdout, "reconfigure"):
        # Windows consoles may default to a legacy code page; the script prints
        # Chinese stage names and paths.
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")

    parser = argparse.ArgumentParser(
        description="用真实模型跑一遍 opresume 全流程（会产生费用，必须加 --yes）。"
    )
    parser.add_argument(
        "--yes",
        action="store_true",
        help="确认调用真实模型并产生费用；不加此参数脚本不会执行。",
    )
    parser.add_argument(
        "--base-url",
        default=DEFAULT_BASE_URL,
        help=f"运行中的后端地址（默认 {DEFAULT_BASE_URL}）。",
    )
    parser.add_argument(
        "--output-dir",
        type=Path,
        default=None,
        help="导出文件保存目录（默认使用系统临时目录）。",
    )
    args = parser.parse_args(argv)

    try:
        return run(args)
    except (RuntimeError, OSError) as exc:
        print(f"\n冒烟失败：{exc}", file=sys.stderr)
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
