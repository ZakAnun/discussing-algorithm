#!/usr/bin/env python3
"""Build and verify bounded, source-attributed algorithm statement files."""
import argparse
import hashlib
import json
import re
import sys
import tempfile
from datetime import datetime, timedelta, timezone
from html.parser import HTMLParser
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "docs" / "problems"
BUDGET = 4000
SOURCE_URL = "https://leetcode.cn/graphql/"
SOURCE_URL_TEMPLATE = "https://leetcode.cn/problems/{slug}/"
DIFFICULTY = {"Easy": "简单", "Medium": "中等", "Hard": "困难"}
BLOCK_TAGS = {
    "address", "article", "blockquote", "div", "dl", "dt", "dd", "figcaption",
    "figure", "footer", "h1", "h2", "h3", "h4", "h5", "h6", "header",
    "main", "ol", "p", "section", "table", "tbody", "td", "th", "thead", "tr",
}


def sha256(data):
    return hashlib.sha256(data).hexdigest()


def serialize(value):
    return json.dumps(value, ensure_ascii=False, separators=(",", ":")) + "\n"


class TextExtractor(HTMLParser):
    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.parts = []
        self.pre = False
        self.sup = 0

    def newline(self):
        self.parts.append("\n")

    def handle_starttag(self, tag, attrs):
        tag = tag.lower()
        if tag in BLOCK_TAGS:
            self.newline()
        elif tag == "br":
            self.newline()
        elif tag == "li":
            self.newline()
            self.parts.append("- ")
        elif tag == "pre":
            self.newline()
            self.parts.append("```\n")
            self.pre = True
        elif tag == "sup":
            self.sup += 1
            self.parts.append("^")
        elif tag == "img":
            self.newline()
            self.parts.append("[图示见 LeetCode 原题]")
            self.newline()

    def handle_endtag(self, tag):
        tag = tag.lower()
        if tag == "pre":
            if self.parts and not "".join(self.parts[-1:]).endswith("\n"):
                self.newline()
            self.parts.append("```")
            self.pre = False
            self.newline()
        elif tag == "sup":
            self.sup = max(0, self.sup - 1)
        elif tag in BLOCK_TAGS or tag == "li":
            self.newline()

    def handle_data(self, data):
        self.parts.append(data)

    def text(self):
        text = "".join(self.parts).replace("\xa0", " ")
        lines = []
        for line in text.splitlines():
            line = re.sub(r"[ \t]+", " ", line).strip()
            if line or (lines and lines[-1]):
                lines.append(line)
        while lines and not lines[0]:
            lines.pop(0)
        while lines and not lines[-1]:
            lines.pop()
        return "\n".join(lines)


def html_text(value):
    parser = TextExtractor()
    parser.feed(value)
    parser.close()
    return parser.text()


def marker(text, names):
    for name in names:
        found = re.search(rf"(?m)^\s*{name}\s*[：:]?\s*", text)
        if found:
            return found.start(), found.end()
    return None


def split_sections(translated):
    text = html_text(translated)
    example = marker(text, (r"示例(?:\s*1)?", r"Examples?", r"Example\s*1"))
    hint = marker(text, ("提示", "约束", "Constraints"))
    follow = marker(text, ("进阶", "Follow-up", "Follow up"))

    start_description = example[0] if example else (hint[0] if hint else len(text))
    description = text[:start_description].strip()
    examples = ""
    if example:
        end = min(x[0] for x in (hint, follow) if x) if hint or follow else len(text)
        examples = text[example[0]:end].strip()
    constraints_text = ""
    if hint:
        end = follow[0] if follow and follow[0] > hint[1] else len(text)
        constraints_text = text[hint[1]:end].strip()
    constraints = []
    for line in constraints_text.splitlines():
        line = line.strip()
        if not line:
            continue
        if line.startswith("- "):
            constraints.append(line[2:].strip())
        elif constraints:
            constraints[-1] = f"{constraints[-1]} {line}"
        else:
            constraints.append(line)
    follow_up = text[follow[1]:].strip() if follow else ""
    if not description:
        raise ValueError("题面缺少题意")
    if not examples:
        raise ValueError("题面缺少示例")
    if not constraints:
        raise ValueError("题面缺少约束")
    return description, examples, constraints, follow_up


def normalize_question(value, source_date):
    if not isinstance(value, dict):
        raise ValueError("题目元数据必须是对象")
    ident = str(value.get("questionFrontendId", "")).strip()
    if not re.fullmatch(r"[1-9][0-9]*", ident):
        raise ValueError(f"非法题号：{ident!r}")
    title = value.get("translatedTitle")
    original_title = value.get("title")
    slug = value.get("titleSlug")
    translated = value.get("translatedContent")
    if not isinstance(title, str) or not title.strip():
        raise ValueError(f"LeetCode {ident}: 缺少中文标题")
    if not isinstance(original_title, str) or not original_title.strip():
        raise ValueError(f"LeetCode {ident}: 缺少英文标题")
    if not isinstance(slug, str) or not re.fullmatch(r"[a-z0-9-]+", slug):
        raise ValueError(f"LeetCode {ident}: 非法 slug")
    if not isinstance(translated, str) or not translated.strip():
        raise ValueError(f"LeetCode {ident}: 缺少中文题面")
    description, examples, constraints, follow_up = split_sections(translated)
    return {
        "schema_version": 1,
        "leetcode_id": ident,
        "title": title.strip(),
        "title_en": original_title.strip(),
        "slug": slug,
        "difficulty": DIFFICULTY.get(value.get("difficulty"), value.get("difficulty", "")),
        "source_url": SOURCE_URL_TEMPLATE.format(slug=slug),
        "source_date": source_date,
        "description": description,
        "examples": examples,
        "constraints": constraints,
        "follow_up": follow_up,
    }


def build_catalog(api_response, source_date):
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", source_date):
        raise ValueError("来源日期必须是 YYYY-MM-DD")
    data = api_response.get("data") if isinstance(api_response, dict) else None
    if not isinstance(data, dict) or not data:
        raise ValueError("官方响应缺少 data")

    problems, seen = [], set()
    for value in data.values():
        if value is None:
            continue
        problem = normalize_question(value, source_date)
        ident = problem["leetcode_id"]
        if ident in seen:
            raise ValueError(f"LeetCode {ident} 重复")
        seen.add(ident)
        text = serialize(problem)
        if len(text.encode("utf-8")) > BUDGET:
            size = len(text.encode("utf-8"))
            raise ValueError(f"LeetCode {ident} 题面文件超预算：{size} bytes")
        problems.append((int(ident), f"{int(ident):04d}.json", text, problem))
    if not problems:
        raise ValueError("官方响应没有题目")
    problems.sort()

    files = {}
    entries = []
    for _, path, text, problem in problems:
        files[path] = text
        entries.append({
            "leetcode_id": problem["leetcode_id"],
            "title": problem["title"],
            "slug": problem["slug"],
            "difficulty": problem["difficulty"],
            "path": path,
            "bytes": len(text.encode("utf-8")),
            "sha256": sha256(text.encode("utf-8")),
        })

    pages = []
    current = []
    page_number = 1

    def flush():
        nonlocal current, page_number
        if not current:
            return
        path = f"page-{page_number:03d}.json"
        text = serialize(current)
        if len(text.encode("utf-8")) > BUDGET:
            raise ValueError(f"索引页 {path} 超预算")
        pages.append({
            "path": path,
            "bytes": len(text.encode("utf-8")),
            "sha256": sha256(text.encode("utf-8")),
        })
        files[path] = text
        page_number += 1
        current = []

    for entry in entries:
        candidate = current + [entry]
        if current and len(serialize(candidate).encode("utf-8")) > BUDGET:
            flush()
        current.append(entry)
    flush()

    root = serialize({
        "schema_version": 1,
        "source": SOURCE_URL,
        "source_date": source_date,
        "budget_bytes": BUDGET,
        "total": len(entries),
        "pages": pages,
    })
    if len(root.encode("utf-8")) > BUDGET:
        raise ValueError("题面根索引超预算")
    files["index.json"] = root
    return files, root


def atomic_write(path, text):
    with tempfile.NamedTemporaryFile(
        mode="w", encoding="utf-8", dir=path.parent, delete=False
    ) as handle:
        temp = Path(handle.name)
        handle.write(text)
    try:
        temp.replace(path)
    finally:
        temp.unlink(missing_ok=True)


def write_catalog(root, files):
    root.mkdir(parents=True, exist_ok=True)
    for relative, text in sorted(files.items()):
        atomic_write(root / relative, text)


def read_checked(root, descriptor, base=None):
    base = (base or root).resolve()
    relative = descriptor.get("path")
    if not isinstance(relative, str) or not relative or Path(relative).is_absolute():
        raise ValueError("非法题面路径")
    path = (base / relative).resolve()
    if not path.is_relative_to(base):
        raise ValueError("题面路径越界")
    data = path.read_bytes()
    if len(data) != descriptor.get("bytes"):
        raise ValueError(f"{relative}: 字节不符，预期 {descriptor.get('bytes')}，实收 {len(data)}")
    if sha256(data) != descriptor.get("sha256"):
        raise ValueError(f"{relative}: SHA-256 不符")
    return path, data


def check_catalog(root):
    root = Path(root).resolve()
    errors = []
    index_path = root / "index.json"
    if not index_path.is_file():
        return [f"{index_path}: 缺少题面索引"]
    try:
        index = json.loads(index_path.read_text(encoding="utf-8"))
        if index.get("schema_version") != 1:
            raise ValueError("unsupported schema_version")
        if index.get("source") != SOURCE_URL:
            raise ValueError("source mismatch")
        if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", index.get("source_date", "")):
            raise ValueError("invalid source_date")
        if index.get("budget_bytes") != BUDGET:
            raise ValueError("invalid budget")
        pages = index.get("pages")
        if not isinstance(pages, list) or not pages:
            raise ValueError("missing pages")
        seen_ids = set()
        expected_files = {"index.json"}
        entries = []
        for descriptor in pages:
            path, data = read_checked(root, descriptor)
            expected_files.add(path.relative_to(root).as_posix())
            page = json.loads(data)
            if not isinstance(page, list):
                raise ValueError(f"{path.name}: 索引页必须是数组")
            entries.extend(page)
        if len(entries) != index.get("total"):
            raise ValueError("索引题数不符")
        for entry in entries:
            path, data = read_checked(root, entry)
            expected_files.add(path.relative_to(root).as_posix())
            problem = json.loads(data)
            ident = problem.get("leetcode_id")
            if ident in seen_ids:
                raise ValueError(f"LeetCode {ident} 重复")
            seen_ids.add(ident)
            if entry.get("leetcode_id") != ident:
                raise ValueError(f"{path.name}: 题号与索引不符")
            if problem.get("title") != entry.get("title"):
                raise ValueError(f"{path.name}: 标题与索引不符")
            if problem.get("slug") != entry.get("slug"):
                raise ValueError(f"{path.name}: slug 与索引不符")
            if problem.get("source_date") != index.get("source_date"):
                raise ValueError(f"{path.name}: 来源日期不符")
            for field in ("description", "examples"):
                if not isinstance(problem.get(field), str) or not problem[field].strip():
                    raise ValueError(f"{path.name}: 缺少 {field}")
            if not isinstance(problem.get("constraints"), list) or not problem["constraints"]:
                raise ValueError(f"{path.name}: 缺少 constraints")
        actual_files = {
            path.relative_to(root).as_posix() for path in root.glob("*.json") if path.is_file()
        }
        if actual_files != expected_files:
            missing = sorted(expected_files - actual_files)
            extra = sorted(actual_files - expected_files)
            raise ValueError(f"文件集不符，缺失 {missing}，多余 {extra}")
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        errors.append(str(exc))
    return errors


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, help="LeetCode GraphQL JSON response")
    parser.add_argument("--source-date", default="")
    parser.add_argument("--output-root", type=Path, default=OUT)
    parser.add_argument("--check", action="store_true")
    args = parser.parse_args()
    if args.check:
        errors = check_catalog(args.output_root)
        if errors:
            print("题面目录校验失败：")
            print("\n".join(f"  - {error}" for error in errors))
            return 1
        print("题面目录校验通过")
        return 0
    if not args.source:
        parser.error("--source is required unless --check is used")
    source_date = args.source_date or datetime.now(
        timezone(timedelta(hours=8))
    ).date().isoformat()
    try:
        response = json.loads(args.source.read_text(encoding="utf-8"))
        files, _ = build_catalog(response, source_date)
        write_catalog(args.output_root, files)
        print(f"已生成 {json.loads(files['index.json'])['total']} 道题面：{args.output_root}")
        return 0
    except (OSError, ValueError, TypeError, json.JSONDecodeError) as exc:
        print(f"生成题面失败：{exc}")
        return 1


if __name__ == "__main__":
    sys.exit(main())
