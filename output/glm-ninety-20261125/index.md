# GLM 固定测试栈实测

每一行是独立运行的完整结果。答卷、模型设置、冻结题集摘要、顺序和语义裁决与逐题报告保存在同名目录。

|批次|方案|题集|正确 / 全部|不可用|P50 秒|P95 秒|
|---|---|---|---:|---:|---:|---:|
|glm90-audited-blind-v1|audited_frame|blind|52/72|5|9.018|33.439|
|glm90-audited-dev-v1|audited_frame|dev|30/36|2|8.79|23.874|
|glm90-bound-dev-v1|bound_glm|dev|30/36|0|10.561|21.328|
|glm90-capability-dev-v1|capability|dev|24/36|2|4.275|32.644|
|glm90-checked-choice-dev-v1|checked_choice|dev|34/36|0|12.487|33.087|
|glm90-checked-dev-v1|checked_source|dev|28/36|0|7.25|16.014|
|glm90-choice-dev-v1|choice_glm|dev|34/36|0|8.864|25.172|
|glm90-clean-dev-v1|clean_glm|dev|29/36|2|9.178|29.868|
|glm90-compact-dev-v1|compact_glm|dev|28/36|0|8.576|31.564|
|glm90-conclusion-dev-v1|conclusion|dev|0/36|36|0.001|0.001|
|glm90-conclusion-dev-v2|conclusion|dev|23/36|2|4.576|26.153|
|glm90-consensus-blind-v1|consensus|blind|59/72|0|10.859|28.845|
|glm90-consensus-dev-v1|consensus|dev|32/36|0|11.082|34.892|
|glm90-decision-dev-v1|decision|dev|18/36|9|4.259|10.853|
|glm90-dialogue-choice-blind-v1|dialogue_choice|blind|64/72|2|12.722|30.456|
|glm90-dialogue-dev-v1|dialogue|dev|26/36|5|4.905|21.411|
|glm90-directed-blind-v1|directed_turn|blind|45/72|9|3.971|20.052|
|glm90-directed-dev-v1|directed_turn|dev|28/36|0|5.19|15.02|
|glm90-editor-dev-v1|evidence_reply|dev|30/36|0|8.429|18.71|
|glm90-frame-dev-v1|chat_frame|dev|25/36|0|5.603|16.02|
|glm90-independent-dev-v1|independent_turn|dev|26/36|4|6.116|45.047|
|glm90-independent-solve-blind-v1|independent_glm|blind|57/72|2|7.19|25.974|
|glm90-independent-solve-dev-v1|independent_glm|dev|32/36|1|6.175|23.805|
|glm90-packet-dev-v1|source_packet|dev|29/36|0|4.175|15.918|
|glm90-production-blind-v1|deployed_glm|blind|63/72|2|13.429|34.148|
|glm90-production-blind-v10|deployed_glm|blind|65/72|0|12.154|25.183|
|glm90-production-blind-v2|deployed_glm|blind|61/72|3|14.233|35.698|
|glm90-production-blind-v3|deployed_glm|blind|63/72|0|12.313|25.683|
|glm90-production-blind-v4|deployed_glm|blind|63/72|2|12.444|29.519|
|glm90-production-blind-v5|deployed_glm|blind|58/72|1|14.209|35.355|
|glm90-production-blind-v6|deployed_glm|blind|64/72|2|15.105|34.891|
|glm90-production-blind-v7|deployed_glm|blind|63/72|1|14.224|34.883|
|glm90-production-blind-v8|deployed_glm|blind|61/72|3|14.527|33.792|
|glm90-production-blind-v9|deployed_glm|blind|61/72|0|13.064|35.511|
|glm90-production-dev-v1|deployed_glm|dev|32/36|0|10.968|25.65|
|glm90-production-dev-v10|deployed_glm|dev|33/36|0|13.41|29.785|
|glm90-production-dev-v4|deployed_glm|dev|31/36|0|11.555|35.779|
|glm90-reader-dev-v1|reader|dev|30/36|0|7.125|20.499|
|glm90-reading-dev-v1|reading|dev|24/36|1|4.268|17.09|
|glm90-readout-blind-v1|readout_glm|blind|58/72|1|11.2|33.611|
|glm90-release-blind-v1|release_glm|blind|52/72|5|11.64|25.028|
|glm90-release-dev-v1|release_glm|dev|30/36|0|8.529|24.404|
|glm90-resolution-dev-v1|resolution|dev|28/36|8|6.0|9.957|
|glm90-resolved-blind-v1|resolved_reply|blind|55/72|0|9.514|33.393|
|glm90-resolved-dev-v1|resolved_reply|dev|35/36|0|8.441|17.413|
|glm90-select-dev-v1|select_evidence|dev|27/36|2|8.785|55.058|
|glm90-semantic-dev-v1|semantic_glm|dev|30/36|1|8.388|25.349|
|glm90-source-reader-dev-v1|source_reader|dev|30/36|2|7.853|50.023|
|glm90-sparse-dev-v1|sparse_context|dev|17/36|8|3.972|14.583|
|glm90-typed-dev-v1|typed_resolution|dev|24/36|2|5.194|23.897|
|glm90-value-dev-v1|direct_value|dev|28/36|0|6.072|22.325|

历史对照的逐题结果、配置、裁决与阶段源码可从 [对照包](comparison-runs.tar.gz) 解压；上线版可直接查看 [验收](production-blind-v10/research.md) 与 [开发集](production-dev-v10/report.md)。
