#!/usr/bin/env python3
"""檢查 ai.agent_skills 各技能之上游 GitHub 倉庫更新與規範基準檔時效。

僅使用 Python 3 標準函式庫；GitHub 查詢優先透過已登入之 `gh api`（享較高 API 配額），
若本機無 `gh` CLI 或未登入，則自動改用 `urllib.request` 呼叫公開 GitHub REST API。
"""

from __future__ import annotations

import argparse
import json
import re
import shutil
import subprocess
import sys
import urllib.error
import urllib.parse
import urllib.request
from dataclasses import asdict, dataclass, field
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CONFIG_PATH = Path(__file__).resolve().with_name("upstream_sources.json")
GITHUB_API_BASE = "https://api.github.com"
MAX_COMMITS_DISPLAY = 15
MAX_FILES_DISPLAY = 25
LAST_VERIFIED_RE = re.compile(r"last_verified_date\s*\**\s*:\s*\**\s*(\d{4}-\d{2}-\d{2})")


@dataclass
class CommitBrief:
    """精簡的 GitHub commit 資訊。"""

    sha: str
    date: str
    message: str
    scope: str = ""


@dataclass
class RepoCheckResult:
    """單一 GitHub 上游來源的檢查結果。"""

    source_id: str
    target_skill: str
    repo: str
    branch: str
    status: str  # up_to_date | updated | error
    baseline_sha: str
    latest_sha: str
    latest_date: str
    ahead_by: int = 0
    integrated_into: list[str] = field(default_factory=list)
    new_commits: list[CommitBrief] = field(default_factory=list)
    changed_files: list[str] = field(default_factory=list)
    error_message: str = ""


@dataclass
class BaselineCheckResult:
    """本機規範基準檔（如 spec_baseline.md）的時效檢查結果。"""

    check_id: str
    target_skill: str
    baseline_file: str
    status: str  # fresh | stale | error
    last_verified_date: str
    age_days: int
    max_age_days: int
    official_urls: list[dict[str, str]] = field(default_factory=list)
    error_message: str = ""


class GitHubClient:
    """封裝 GitHub REST API 唯讀查詢（優先 gh CLI，退回 HTTPS）。"""

    def __init__(self, prefer_gh: bool = True) -> None:
        self.use_gh = bool(prefer_gh and shutil.which("gh"))

    def get_json(self, endpoint: str) -> Any:
        """查詢 GitHub API 端點並回傳解析後的 JSON。"""
        clean_endpoint = endpoint.lstrip("/")
        if self.use_gh:
            try:
                return self._fetch_via_gh(clean_endpoint)
            except RuntimeError:
                return self._fetch_via_https(clean_endpoint)
        return self._fetch_via_https(clean_endpoint)

    def _fetch_via_gh(self, endpoint: str) -> Any:
        proc = subprocess.run(
            ["gh", "api", endpoint],
            capture_output=True,
            text=True,
            encoding="utf-8",
            timeout=20,
        )
        if proc.returncode != 0:
            raise RuntimeError(proc.stderr.strip() or f"gh api failed ({proc.returncode})")
        return json.loads(proc.stdout)

    def _fetch_via_https(self, endpoint: str) -> Any:
        url = f"{GITHUB_API_BASE}/{endpoint}"
        req = urllib.request.Request(
            url,
            headers={
                "Accept": "application/vnd.github+json",
                "User-Agent": "ai-agent-skills-upstream-checker/2.0",
            },
        )
        try:
            with urllib.request.urlopen(req, timeout=20) as resp:
                return json.loads(resp.read().decode("utf-8"))
        except urllib.error.HTTPError as exc:
            body = exc.read().decode("utf-8", errors="ignore")
            raise RuntimeError(f"HTTP {exc.code}: {body[:200]}") from exc
        except urllib.error.URLError as exc:
            raise RuntimeError(f"網路連線失敗：{exc.reason}") from exc


def _first_line(msg: str) -> str:
    return msg.splitlines()[0].strip() if msg else ""


def _short_date(iso_str: str) -> str:
    return iso_str[:10] if iso_str else ""


def _check_whole_repo(client: GitHubClient, source: dict[str, Any]) -> RepoCheckResult:
    repo = source["repo"]
    branch = source.get("branch", "main")
    baseline = source["baseline_sha"]
    target_skill = source.get("target_skill", "-")
    integrated = list(source.get("integrated_into", []))

    head_data = client.get_json(f"repos/{repo}/commits/{urllib.parse.quote(branch)}")
    latest_sha = head_data["sha"]
    latest_date = head_data["commit"]["committer"]["date"]

    if latest_sha == baseline:
        return RepoCheckResult(
            source_id=source["id"],
            target_skill=target_skill,
            repo=repo,
            branch=branch,
            status="up_to_date",
            baseline_sha=baseline,
            latest_sha=latest_sha,
            latest_date=latest_date,
            integrated_into=integrated,
        )

    cmp_data = client.get_json(f"repos/{repo}/compare/{baseline}...{latest_sha}")
    ahead_by = int(cmp_data.get("ahead_by", 0))
    raw_commits = list(cmp_data.get("commits", []))
    commits = [
        CommitBrief(
            sha=c["sha"],
            date=c["commit"]["committer"]["date"],
            message=_first_line(c["commit"]["message"]),
        )
        for c in reversed(raw_commits[-MAX_COMMITS_DISPLAY:])
    ]
    files = [f["filename"] for f in cmp_data.get("files", [])[:MAX_FILES_DISPLAY]]

    status = "updated" if ahead_by > 0 or commits else "up_to_date"
    return RepoCheckResult(
        source_id=source["id"],
        target_skill=target_skill,
        repo=repo,
        branch=branch,
        status=status,
        baseline_sha=baseline,
        latest_sha=latest_sha,
        latest_date=latest_date,
        ahead_by=ahead_by,
        integrated_into=integrated,
        new_commits=commits,
        changed_files=files,
    )


def _check_scoped_paths(client: GitHubClient, source: dict[str, Any]) -> RepoCheckResult:
    repo = source["repo"]
    branch = source.get("branch", "main")
    target_skill = source.get("target_skill", "-")
    path_baselines: dict[str, str] = source["paths"]
    integrated = list(source.get("integrated_into", []))

    new_commits: list[CommitBrief] = []
    latest_dates: list[str] = []

    for sub_path, base_sha in path_baselines.items():
        query = urllib.parse.urlencode({"sha": branch, "path": sub_path, "per_page": 15})
        commits_data = client.get_json(f"repos/{repo}/commits?{query}")
        if not commits_data:
            continue
        latest_dates.append(commits_data[0]["commit"]["committer"]["date"])
        for c in commits_data:
            if c["sha"] == base_sha:
                break
            new_commits.append(
                CommitBrief(
                    sha=c["sha"],
                    date=c["commit"]["committer"]["date"],
                    message=_first_line(c["commit"]["message"]),
                    scope=sub_path,
                )
            )

    latest_date = max(latest_dates) if latest_dates else source.get("baseline_date", "")
    baseline_summary = f"{len(path_baselines)} path(s)"
    all_same = not new_commits
    latest_summary = (
        baseline_summary
        if all_same
        else f"{len({c.scope for c in new_commits})} path(s) updated"
    )
    return RepoCheckResult(
        source_id=source["id"],
        target_skill=target_skill,
        repo=repo,
        branch=branch,
        status="up_to_date" if all_same else "updated",
        baseline_sha=baseline_summary,
        latest_sha=latest_summary,
        latest_date=latest_date,
        ahead_by=len(new_commits),
        integrated_into=integrated,
        new_commits=new_commits[:MAX_COMMITS_DISPLAY],
    )


def check_source(client: GitHubClient, source: dict[str, Any]) -> RepoCheckResult:
    """檢查單一 GitHub 上游來源項目。"""
    try:
        if source.get("paths"):
            return _check_scoped_paths(client, source)
        return _check_whole_repo(client, source)
    except Exception as exc:  # noqa: BLE001 - 需完整彙整各倉庫失敗訊息不中斷其餘檢查
        return RepoCheckResult(
            source_id=source["id"],
            target_skill=source.get("target_skill", "-"),
            repo=source["repo"],
            branch=source.get("branch", "main"),
            status="error",
            baseline_sha=source.get("baseline_sha", "scoped"),
            latest_sha="-",
            latest_date="-",
            integrated_into=list(source.get("integrated_into", [])),
            error_message=str(exc),
        )


def check_baseline_age(item: dict[str, Any], today: date) -> BaselineCheckResult:
    """檢查本機規範基準檔的 last_verified_date 是否超過建議天數。"""
    rel_file = item["baseline_file"]
    max_age = int(item.get("max_age_days", 30))
    urls = list(item.get("official_urls", []))
    target_path = REPO_ROOT / rel_file

    try:
        content = target_path.read_text(encoding="utf-8")
        match = LAST_VERIFIED_RE.search(content)
        if not match:
            raise ValueError("檔案中找不到 last_verified_date: YYYY-MM-DD")
        verified_str = match.group(1)
        verified_date = date.fromisoformat(verified_str)
        age_days = (today - verified_date).days
        status = "stale" if age_days >= max_age else "fresh"
        return BaselineCheckResult(
            check_id=item["id"],
            target_skill=item.get("target_skill", "-"),
            baseline_file=rel_file,
            status=status,
            last_verified_date=verified_str,
            age_days=age_days,
            max_age_days=max_age,
            official_urls=urls,
        )
    except Exception as exc:  # noqa: BLE001
        return BaselineCheckResult(
            check_id=item["id"],
            target_skill=item.get("target_skill", "-"),
            baseline_file=rel_file,
            status="error",
            last_verified_date="-",
            age_days=-1,
            max_age_days=max_age,
            official_urls=urls,
            error_message=str(exc),
        )


def mark_synced(config_path: Path, source_id: str, client: GitHubClient) -> int:
    """將指定來源的基準 SHA 更新為目前上游最新 commit。"""
    config = json.loads(config_path.read_text(encoding="utf-8"))
    sources = config.get("sources", [])
    target = next((s for s in sources if s["id"] == source_id), None)
    if target is None:
        print(f"找不到來源 ID：{source_id}", file=sys.stderr)
        return 2

    repo = target["repo"]
    branch = target.get("branch", "main")
    if target.get("paths"):
        for sub_path in list(target["paths"].keys()):
            query = urllib.parse.urlencode({"sha": branch, "path": sub_path, "per_page": 1})
            data = client.get_json(f"repos/{repo}/commits?{query}")
            if data:
                target["paths"][sub_path] = data[0]["sha"]
        target["baseline_date"] = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    else:
        head_data = client.get_json(f"repos/{repo}/commits/{urllib.parse.quote(branch)}")
        target["baseline_sha"] = head_data["sha"]
        target["baseline_date"] = head_data["commit"]["committer"]["date"]

    config["updated_at"] = datetime.now().strftime("%Y-%m-%d")
    config_path.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"已將 {source_id} ({repo}) 基準更新至最新上游狀態。")
    return 0


def format_markdown(
    repo_results: list[RepoCheckResult],
    baseline_results: list[BaselineCheckResult],
    checked_at: str,
) -> str:
    """將檢查結果格式化為繁體中文 Markdown 報告。"""
    updated_count = sum(1 for r in repo_results if r.status == "updated")
    error_count = sum(1 for r in repo_results if r.status == "error")
    stale_count = sum(1 for b in baseline_results if b.status == "stale")

    lines = [
        "# 技能庫上游更新與基準時效檢查報告",
        "",
        f"- **檢查時間**：{checked_at}",
        (
            f"- **GitHub 來源**：{len(repo_results)} 項"
            f"（有更新：{updated_count}、已是最新：{len(repo_results) - updated_count - error_count}、查詢失敗：{error_count}）"
        ),
        f"- **規範基準檔**：{len(baseline_results)} 項（超過時效建議複查：{stale_count}）",
    ]

    if repo_results:
        lines.extend([
            "",
            "## 一、GitHub 上游倉庫檢查總覽",
            "",
            "| 目標技能 | 來源 ID | GitHub Repo | 狀態 | 基準 → 最新 | 最新日期 | 對應模組 |",
            "|---|---|---|---|---|---|---|",
        ])
        for r in repo_results:
            if r.status == "up_to_date":
                status_text = "已是最新"
            elif r.status == "updated":
                status_text = f"有 {r.ahead_by} 筆新 commit"
            else:
                status_text = "查詢失敗"

            base_disp = r.baseline_sha[:7] if len(r.baseline_sha) == 40 else r.baseline_sha
            late_disp = r.latest_sha[:7] if len(r.latest_sha) == 40 else r.latest_sha
            ver_disp = base_disp if base_disp == late_disp else f"`{base_disp}` → `{late_disp}`"
            targets = "、".join(f"`{p}`" for p in r.integrated_into[:2])
            if len(r.integrated_into) > 2:
                targets += " 等"
            lines.append(
                f"| `{r.target_skill}` | `{r.source_id}` | [{r.repo}](https://github.com/{r.repo}) | "
                f"{status_text} | {ver_disp} | {_short_date(r.latest_date)} | {targets} |"
            )

    updated_items = [r for r in repo_results if r.status == "updated"]
    if updated_items:
        lines.extend(["", "## 二、有更新之上游明細（供評估是否同步）", ""])
        for r in updated_items:
            lines.append(f"### `{r.source_id}` → `{r.target_skill}`（`{r.repo}`）")
            lines.append(f"- 影響參考模組：{', '.join(f'`{p}`' for p in r.integrated_into)}")
            if len(r.baseline_sha) == 40:
                lines.append(f"- 比對連結：https://github.com/{r.repo}/compare/{r.baseline_sha}...{r.latest_sha}")
            else:
                lines.append(f"- 倉庫連結：https://github.com/{r.repo}")
            lines.append("- **最新 Commit（由新到舊）**：")
            for c in r.new_commits:
                scope_prefix = f"[{c.scope}] " if c.scope else ""
                lines.append(f"  - `{c.sha[:7]}` ({_short_date(c.date)}) {scope_prefix}{c.message}")
            if r.ahead_by > len(r.new_commits):
                lines.append(f"  - ……（尚有其餘 {r.ahead_by - len(r.new_commits)} 筆 commit）")
            if r.changed_files:
                lines.append(f"- **異動檔案（前 {len(r.changed_files)} 筆）**：" + ", ".join(f"`{f}`" for f in r.changed_files))
            lines.append("")

    if baseline_results:
        lines.extend([
            "",
            "## 三、規範基準檔時效檢查",
            "",
            "| 目標技能 | 基準檔 | 最近查證日 | 距今天數 | 建議上限 | 狀態 |",
            "|---|---|---|---|---|---|",
        ])
        for b in baseline_results:
            if b.status == "fresh":
                b_status = "效期內"
            elif b.status == "stale":
                b_status = "⚠️ 已逾期（建議聯網複查官方 Changelog）"
            else:
                b_status = f"讀取失敗：{b.error_message}"
            age_disp = f"{b.age_days} 天" if b.age_days >= 0 else "-"
            lines.append(
                f"| `{b.target_skill}` | `{b.baseline_file}` | {b.last_verified_date} | {age_disp} | {b.max_age_days} 天 | {b_status} |"
            )

        stale_items = [b for b in baseline_results if b.status == "stale"]
        for b in stale_items:
            lines.append("")
            lines.append(f"- **`{b.target_skill}` 官方複查來源**：")
            for u in b.official_urls:
                lines.append(f"  - {u['name']}：{u['url']}")

    error_items = [r for r in repo_results if r.status == "error"]
    if error_items:
        lines.extend(["", "## 查詢失敗項目", ""])
        for r in error_items:
            lines.append(f"- `{r.source_id}` (`{r.repo}`): {r.error_message}")

    lines.extend([
        "",
        "---",
        "> **同步提醒**：確認並手動將上游更新併入對應技能後，可執行下列指令更新該項基準 SHA：",
        "> `py -3.13 scripts/check_upstream.py --mark-synced <source_id>`",
    ])
    return "\n".join(lines) + "\n"


def parse_args(argv: list[str] | None = None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(
        description="檢查 ai.agent_skills 各技能之上游 GitHub 倉庫更新與規範基準檔時效。"
    )
    parser.add_argument(
        "--config",
        type=Path,
        default=DEFAULT_CONFIG_PATH,
        help="上游來源清單 JSON 路徑（預設為同目錄 upstream_sources.json）",
    )
    parser.add_argument(
        "--skill",
        help="只檢查指定目標技能（例如 project/frontend-suite、project/document-skills）",
    )
    parser.add_argument("--json", action="store_true", help="以 JSON 格式輸出結果")
    parser.add_argument("--out", type=Path, help="將報告寫入指定檔案（UTF-8）")
    parser.add_argument(
        "--mark-synced",
        metavar="SOURCE_ID",
        help="將指定 SOURCE_ID 的基準 SHA 更新為上游最新狀態（請於人工合併完成後執行）",
    )
    parser.add_argument(
        "--no-gh",
        action="store_true",
        help="強制略過 gh CLI，直接使用公開 HTTPS GitHub REST API",
    )
    parser.add_argument(
        "--fail-on-updates",
        action="store_true",
        help="若偵測到上游更新或基準逾期時回傳結束碼 1（預設回傳 0）",
    )
    return parser.parse_args(argv)


def main(argv: list[str] | None = None) -> int:
    args = parse_args(argv)
    if not args.config.is_file():
        print(f"找不到設定檔：{args.config}", file=sys.stderr)
        return 2

    client = GitHubClient(prefer_gh=not args.no_gh)

    if args.mark_synced:
        return mark_synced(args.config, args.mark_synced, client)

    config = json.loads(args.config.read_text(encoding="utf-8"))
    sources = config.get("sources", [])
    baseline_checks = config.get("baseline_checks", [])

    if args.skill:
        sources = [s for s in sources if s.get("target_skill") == args.skill]
        baseline_checks = [b for b in baseline_checks if b.get("target_skill") == args.skill]

    repo_results = [check_source(client, src) for src in sources]
    today = datetime.now().astimezone().date()
    baseline_results = [check_baseline_age(item, today) for item in baseline_checks]
    checked_at = datetime.now().astimezone().strftime("%Y-%m-%d %H:%M %Z")

    if args.json:
        payload = {
            "checked_at": checked_at,
            "repo_results": [asdict(r) for r in repo_results],
            "baseline_results": [asdict(b) for b in baseline_results],
        }
        output_text = json.dumps(payload, ensure_ascii=False, indent=2) + "\n"
    else:
        output_text = format_markdown(repo_results, baseline_results, checked_at)

    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(output_text, encoding="utf-8")

    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    print(output_text, end="")

    has_updates = any(r.status == "updated" for r in repo_results) or any(
        b.status == "stale" for b in baseline_results
    )
    if args.fail_on_updates and has_updates:
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
