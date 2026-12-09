import json
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))

import problem_catalog


EXPECTED_IDS = {
    "1", "3", "11", "15", "19", "20", "21", "22", "34", "39", "46", "49",
    "53", "70", "78", "102", "104", "112", "141", "146", "155", "198",
    "206", "209", "226", "236", "283", "322", "347", "438", "704", "739",
    "904", "1143",
}


def question(
    ident="1",
    title="Two Sum",
    translated_title="两数之和",
    slug="two-sum",
    difficulty="Easy",
):
    content = (
        "<p>给定一个整数数组 <code>nums</code> 和目标值 <code>target</code>，"
        "返回和为目标值的两个下标。</p>"
        f'<p><strong class="example">示例 1：</strong></p>'
        "<pre><strong>输入：</strong>nums = [2,7,11,15], target = 9\n"
        "<strong>输出：</strong>[0,1]</pre>"
        "<p><strong>提示：</strong></p>"
        "<ul><li><code>2 &lt;= nums.length &lt;= 10<sup>4</sup></code></li>"
        "<li><strong>只会存在一个有效答案</strong></li></ul>"
        "<p><strong>进阶：</strong>尝试设计时间复杂度小于 <code>O(n²)</code> 的算法。</p>"
    )
    return {
        "questionFrontendId": ident,
        "title": title,
        "translatedTitle": translated_title,
        "titleSlug": slug,
        "difficulty": difficulty,
        "content": content,
        "translatedContent": content,
    }


class ProblemCatalogTest(unittest.TestCase):
    def test_build_creates_sections_and_checksummed_index(self):
        files, root = problem_catalog.build_catalog(
            {"data": {"q0": question()}}, "2026-12-09"
        )
        problem = json.loads(files["0001.json"])
        index = json.loads(root)

        self.assertEqual(problem["leetcode_id"], "1")
        self.assertEqual(problem["source_date"], "2026-12-09")
        self.assertIn("返回和为目标值", problem["description"])
        self.assertIn("nums = [2,7,11,15]", problem["examples"])
        self.assertEqual(
            problem["constraints"],
            ["2 <= nums.length <= 10^4", "只会存在一个有效答案"],
        )
        self.assertIn("O(n²)", problem["follow_up"])
        self.assertEqual(index["total"], 1)
        descriptor = index["pages"][0]
        page = json.loads(files[descriptor["path"]])
        self.assertEqual(page[0]["path"], "0001.json")
        self.assertEqual(
            page[0]["sha256"],
            problem_catalog.sha256(files["0001.json"].encode()),
        )

    def test_duplicate_question_number_is_rejected(self):
        with self.assertRaisesRegex(ValueError, "重复"):
            problem_catalog.build_catalog(
                {"data": {"q0": question(), "q1": question()}}, "2026-12-09"
            )

    def test_problem_over_transport_budget_is_rejected(self):
        large = question()
        large["translatedContent"] = large["translatedContent"].replace(
            '<p><strong class="example">',
            "<p>" + ("超长题面" * 1000) + '</p><p><strong class="example">',
        )
        with self.assertRaisesRegex(ValueError, "预算"):
            problem_catalog.build_catalog({"data": {"q0": large}}, "2026-12-09")

    def test_missing_chinese_statement_is_rejected(self):
        untranslated = question()
        untranslated["translatedContent"] = ""
        with self.assertRaisesRegex(ValueError, "中文题面"):
            problem_catalog.build_catalog(
                {"data": {"q0": untranslated}}, "2026-12-09"
            )

    def test_check_detects_missing_or_changed_problem(self):
        files, _ = problem_catalog.build_catalog(
            {"data": {"q0": question()}}, "2026-12-09"
        )
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            problem_catalog.write_catalog(root, files)
            self.assertEqual(problem_catalog.check_catalog(root), [])
            (root / "0001.json").write_text("{}\n", encoding="utf-8")
            errors = problem_catalog.check_catalog(root)
            self.assertTrue(any("摘要" in error or "字节" in error for error in errors))

    def test_committed_catalog_covers_all_34_questions(self):
        errors = problem_catalog.check_catalog(ROOT / "docs" / "problems")
        self.assertEqual(errors, [])
        index = json.loads((ROOT / "docs" / "problems" / "index.json").read_text())
        self.assertEqual(index["total"], 34)
        seen = set()
        for descriptor in index["pages"]:
            page = json.loads(
                (ROOT / "docs" / "problems" / descriptor["path"]).read_text()
            )
            seen.update(row["leetcode_id"] for row in page)
        self.assertEqual(seen, EXPECTED_IDS)


if __name__ == "__main__":
    unittest.main()
