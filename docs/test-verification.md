# 可复现的离线测试

在仓库根目录使用项目解释器执行：

```bash
./venv/bin/python scripts/verify-tests.py --output-dir /tmp/qq-hermes-tests-run-001
```

输出目录必须是新的目录，避免覆盖前次证据。默认运行全部 `tests`；可在命令末尾
指定测试文件或 nodeid。入口固定 `GROUP_IDS=101,202`、`TARGET_GROUP_ID=101`，清除
可能隐式筛选用例的 `PYTEST_ADDOPTS` / `PYTEST_PLUGINS`。共享 `tests/conftest.py`
负责关闭普通合成测试对私有存储/学习的访问；专项测试显式使用临时存储和设置。

每次运行保留：

- `manifest.json`：准确命令、HEAD、Python/依赖版本、字体/FreeType/zlib 指纹、
  受测 Python 文件哈希、合成群配置。不会保存环境变量全集或凭据。
- `pytest.log` / `junit.xml`：本次运行的原始结果。
- `result.json`：真实 pytest 退出码、计数核对、准确失败身份及逐模块数量。

入口不会跳过或 xfail 研究测试。历史 18 个冻结研究失败在
`tests/fixtures/frozen_research_failures.json` 中按身份列出，仅用于区分已知和新增失败；
任何失败仍保留非零退出码。清单来自第一次修复的精确审计，不包含 OCR 基准失败。
`known_research_observed` 表示本次确实执行到的清单条目；没有出现的条目不能视为通过。
完整运行和定向运行需要分别报告，不能用历史 pytest 缓存给本次结果补分类。

字体缺失或渲染依赖差异可能使冻结 OCR 合成夹具的字节哈希不匹配。先核对本次
`manifest.json` 和失败栈：字体使用系统安装的
`/usr/share/fonts/opentype/noto/NotoSansCJK-Medium.ttc`；已验证环境的完整指纹保存在
`docs/research/2026-10-23-functional-review-followup/evidence.json`。没有相同指纹时不能
断言仅由某个包版本导致，也不能直接重写冻结哈希、放宽门禁或批量跳过测试。

完整套件可能保留冻结研究失败。审核时同时查看 `unexpected_failed`、`errors`、
`totals_match` 和原日志；“没有新增产品失败”不等于 pytest 全绿。测试入口本身
由 `tests/test_verify_tests_script.py` 验证退出码、同次归因与计数不一致检测。
