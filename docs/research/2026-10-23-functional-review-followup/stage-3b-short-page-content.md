# 阶段 3B：旧网页验证路径保留短正文

目标：合法短公告不再在默认 fetch / `_PageVerifier` 路径被判成 empty_content。
唯一变量为既有 `_TextExtractor` 对非空可见段落的最小长度条件；不改变 native
read_url、搜索策略、provider、请求数或预算。

基线复现包括三个失败：仅含短中文标题/段落的公告整页为空、长段落混排时短中文
条件丢失、简短英文段落整页为空。新增测试经过 mock HTML HTTP → SafePageFetcher
→ _PageVerifier 的实际链条，不只检查私有辅助函数。每个显式操作只发一个 mock 请求。

实现边界：删除未有测量依据的 24 字门槛，保留非空判断。脚本、样式、noscript、
template、svg、canvas 与纯空白仍不成为正文；既有字节/段落/输出上限、公共 URL
和 SSRF 保护、下载截止时间保持原状。相关性排序本阶段不调整，不增加关键词否决。

修复前新增回归合计 7 failed、11 passed，本阶段占 3 个失败。旧默认 fetch 返回
empty_content，或成功但遗漏短段；原 native read_url 短正文测试已经通过，不能将
此次修复的效果外推到该路径。原始证据位于 `/tmp/qq-hermes-followup-prerepair.*`。

完成后须验证默认 fetch/verifier 正例、空白/阻断元素反例、native read_url 不退化，
并复用已有 SSRF、重定向、超限、超时、长网页和分页测试。只声明合成样本兼容性
改善，不声称真实流量提升或重新通过冻结 OCR 门禁。恢复长度条件即可回滚。

实现完成：仅将长度条件改为非空判断；相关性排序、解析截断与网络 owner 不变。
短正文、新旧读取路径、page fetch、长网页、search runtime 与 answer context
capacity 共 **50 passed**（1.33 秒）；后续合并回归 **747 passed**，覆盖 DNS/
重定向/SSRF、超限/超时、搜索编排/预算以及既有群隔离和删除生效合同。
源码回滚补丁为 `stage-3b.patch`，可通过 `git apply -R` 独立撤回；提交位置见最终
实施记录。本阶段没有增加真实页面请求或模型调用。
