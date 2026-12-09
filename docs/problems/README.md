# Algorithm statements

`index.json` 是题面根索引；每个 `page-NNN.json` 最多 4000 UTF-8 字节，列出题号、标题、难度、题面路径、字节数和 SHA-256。每个四位题号 JSON 保存当次核对的 LeetCode 中文题意、示例、约束、进阶说明和官方来源链接。

生成来源是 `https://leetcode.cn/graphql/`，当前来源日期为 `2026-12-09`。题面用于面试练习展示，不替代 LeetCode 原题页；代码与历史笔记仍是补充资料。

校验：

```bash
python3 -m unittest discover -s tests
python3 scripts/problem_catalog.py --check
```

从 GraphQL JSON 响应重新生成：

```bash
python3 scripts/problem_catalog.py \
  --source /tmp/leetcode-response.json \
  --source-date 2026-12-09
```

所有索引与题目文件都会核对路径、字节数和 SHA-256；缺失、篡改、重复题号或超预算都会失败。
