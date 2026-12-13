# 滞页 · 手抄乐谱数字化候选排序

八页音像室保管一部手抄合唱谱。馆员要把散页交给影像修复员，先按谱册和声部串接，再输出保留原页码和缺页提示的工单。

## 启动

```sh
python3 -m app demo
python3 -m unittest -q
docker compose up --build --wait
```

API 默认监听 `127.0.0.1:19831`。本地 CLI 操作通过 `python3 -m app commands --role operator` 查看。
服务端使用 Python 3.11.2 标准库。SQLite 持久化、HTTP 调用、权限及备份流程见 [运行文档](docs/operating.md)。
演示账号及登录方式见 [角色说明](docs/roles.md)。

## 业务记录

- **馆藏谱册**。装订保留真实叶编号及单双面布局，各次扫描用同一边界。。写入 `catalog-codex`，查询 `list-codex`，操作 `codex-signature`。
- **扫描页束**。保留原图束叶范围与方向。重拍前可作废旧图束。。写入 `submit-scan`，查询 `list-exposure`，操作 `scan-leaves`, `void-scan`。
- **声部区间**。声部标注只在可用页束上生效，低置信区间导向人工校对。。写入 `mark-voice`，查询 `list-voice`，操作 `voice-intervals`。
- **拼页范围**。按册、当前可用扫描、最低分辨率和声部缩小候选。。写入 `request-voice-pages`，查询 `list-request`，操作 `scan-voice-shortlist`。
- **拼页清单**。按物理叶顺序为每个声部挑来源，显式留缺，超过缺页预算停止下发。。写入 `file-assembly`，查询 `list-assembly`，操作 `compose-ordered-leaves`。

## CLI 示例

```sh
python3 -m app seed
python3 -m app call codex-signature --role viewer --body '{"record_id": "book-hush"}'
python3 -m app call compose-ordered-leaves --role viewer --body '{"record_id": "join-4"}'
python3 -m app call void-scan --role admin --body '{"record_id": "scan-17", "expected": 1}'
python3 -m app call compose-ordered-leaves --role viewer --body '{"record_id": "join-4"}'
```

示例记录和验证命令在 `fixtures/`、`tests/`。授权边界和动作返回的记录版次均可从 HTTP 响应核查。
