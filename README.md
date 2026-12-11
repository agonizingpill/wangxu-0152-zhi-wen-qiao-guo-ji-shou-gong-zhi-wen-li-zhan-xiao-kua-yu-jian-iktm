# 纸纹桥 · 国际手工纸纹理展销跨语检索

手工纸纹理留样、展销货品及多语译名和相关性标注经在线校验后生成可追溯语言版与在线货量的检索结果。主要处理译名或相关性标注变化立即使已发语言版进入重新门禁，库存售罄不回显。

## 启动和演示

```sh
python3 -m app demo
python3 -m app seed
python3 -m app commands --role operator
python3 -m app call score-locale --role operator --body '{"language":"fr"}'
python3 -m unittest -q
```

Docker 启动使用 `docker compose up -d --build --wait`。Gateway 监听 `http://127.0.0.1:19911`，可用 `GET /health` 探测。`SERVICE_PORT` 可覆盖端口，`SERVICE_DATABASE` 可覆盖本地 SQLite 路径。`./data/service.sqlite3` 为默认本地文件。结束时运行 `docker compose down`；仅需清除本地状态时追加 `-v`。

HTTP 先 `POST /session` 取得短期令牌，然后将 JSON 发送给 `POST /commands/<命令>`。角色和本地演示口令对应 `admin/admin-demo`、`operator/operator-demo`、`viewer/viewer-demo`。详细 HTTP 协议见 [接口说明](docs/http.md)，通用配置见 [.env.example](.env.example)。

## 业务操作

- 三角色均可用 `texture-record`、`workshop-swatches`、`grammage-range`、`surface-families`、`touch-grade`、`lightweight-sample`、`sheet-record`、`maker-catalog`、`texture-availability`、`region-offer`、`paper-supply`、`term-record`、`sample-vocab`、`language-variants`、`high-confidence`、`judgment-record`、`locale-probes`、`exact-label`、`graded-levels`、`query-coverage`、`edition-record`、`release-book`、`language-status`、`high-quality-release`、`fair-lookup`、`trial-sheet`、`trial-group`、`trial-score`。
- 操作员和管理员可用 `withdrawn-textures`、`offer-sheet`、`withdrawn-sheets`、`weight-stock`、`reduce-stock`、`submit-translation`、`waiting-terms`、`surface-names`、`label-query`、`wrong-texture-labels`、`void-labels`、`score-locale`、`stale-release-book`、`releases-sample-floor`、`open-sheets`、`trial-open`。
- 管理员专用 `register-texture`、`withdraw-texture`、`remove-sheet`、`retracted-terms`、`accept-translation`、`retract-translation`、`discard-judgment`、`publish-locale`。

[值班交接](docs/shift.md)列出工作流、业务规则和故障分支。实例数据放在 `fixtures/day.json`，业务处理位于 `domain/`，`runtime/` 提供本地 HTTP、授权、审计与 SQLite WAL，`tests/` 包含回归测试。

## 运行环境

使用 Python 3.11.2 标准库及 SQLite WAL。Compose 启动 API、Gateway、Worker、存储健康检查和审计五个服务，共用名为 `state` 的持久化卷。自带 `unittest` 测试套件，也可用环境已有的 `pytest -q` 执行。许可见 [MIT LICENSE](LICENSE)。
