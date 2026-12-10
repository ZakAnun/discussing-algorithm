# discussing-algorithm

个人算法刷题与面试复习仓库：Java 题解 + GitHub Issues 笔记 + Pages 归档。

## 工程作用

| 模块 | 作用 |
|------|------|
| 面试主线 | 2026-09 · 9 Topic / 30 题 |
| Issues | 按 Topic 记思路（[#5](https://github.com/ZakAnun/discussing-algorithm/issues/5) 总目录，[#6](https://github.com/ZakAnun/discussing-algorithm/issues/6)–[#14](https://github.com/ZakAnun/discussing-algorithm/issues/14)） |
| Pages | [在线速查](https://zakanun.github.io/discussing-algorithm/)：**闭卷复习卡** + 核心要点 + 题解链接 |
| 独立题面 | `docs/problems/`：34 道题的 LeetCode 官方中文题意、示例与约束，按 4000 字节小文件及摘要索引保存 |
| 历史代码 | 早期每日一题、树练习等 |

题目来自 [LeetCode 中国站](https://leetcode-cn.com/)，思路参考 [labuladong](https://github.com/labuladong/fucking-algorithm)。欢迎在 Issue 讨论。

**30 题路径**：`app/src/main/java/com/zak/da/template/leetcode/editor/cn/`

**间隔复习**：Pages [闭卷复习卡](https://zakanun.github.io/discussing-algorithm/#interview-topic-review) · [题解速览](https://zakanun.github.io/discussing-algorithm/#interview-topic-solutions)（30 题一句话解法 + Java 链接）。维护数据：`TOPIC_REVIEW`、`SOLUTION_HINTS`（`scripts/interview_sections.py`）。

## 目录

```text
app/src/main/java/com/zak/da/
  template/leetcode/editor/cn/   # 题解（含 30 题）
  tree/  daily/                  # 早期练习
scripts/
  generate-pages.py              # 生成 docs/index.md
  interview_sections.py          # 提纲与核心要点数据
  problem_catalog.py             # 生成并校验 docs/problems 题面目录
  run-demo.sh                    # 单题运行
docs/                            # GitHub Pages
  problems/                      # 题面 JSON、分页索引与维护说明
```

## 常用命令

```bash
# 跑一题
bash scripts/run-demo.sh app/src/main/java/com/zak/da/template/leetcode/editor/cn/TwoSum.java

# 更新 Pages（含 index.md 与侧边导航 include）
bash scripts/run-generate-pages.sh

# 校验 34 道独立题面的题号、路径、字节数和摘要
python3 -m unittest discover -s tests
python3 scripts/problem_catalog.py --check
```

提交 `docs/index.md`、`docs/_includes/interview-sidebar.html` 及布局/CSS 后 push `master`，Pages 生效。右下角 **导航** 打开右侧悬浮抽屉（不占正文宽度）；分组用 **▸** 展开/折叠。
