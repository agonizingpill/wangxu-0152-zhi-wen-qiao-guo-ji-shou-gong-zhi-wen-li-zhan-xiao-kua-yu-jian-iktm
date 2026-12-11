# 纸纹桥 · 国际手工纸纹理展销跨语检索值班交接

上游提供手工纸纹理留样、展销货品及多语译名和相关性标注，下游采用可追溯语言版与在线货量的检索结果。

译名或相关性标注变化立即使已发语言版进入重新门禁，库存售罄不回显。在线计算依据为去音标词项 Jaccard 召回和带最差查询 NDCG@5 阈值的语言版发布。

## 模块和业务规则

- 纸面纹理登记。按纸浆成形纹理、粗糙度和克重维护样本分类；线上词义只对应在展纹理。
- 展销的纸张目录。纸张货品必须对应已登记的纹理，库存下降或撤摊可使实际展销候选失去资格。
- 译名裁决。每种语言的纹理名称与样本保留证据置信度。签审撤回使候选词实时失效，禁止词义交叉污染。
- 分语查询相关性标注。有明确地域语言的查询与纹理相关度 0–3 级；以排名 NDCG@5 检查候选，错误高排则无法发布。
- 跨语言检索发布。按分语言最差查询门禁发布，保留译名与标注集合指纹；发布后库存实时，词版变动切回人工目录。
- 试读单安排。每组六张单各放至多五种在展纸样；六种都在展时每种上桌五次、打头一次；同盒纹理相邻、两盒交替打头。单上 NDCG@5 对开单时登记的有效标注计算，凭组号和单号回查。

## 使用演示记录走完整班次

1. `score-locale`（operator）提交 `{"language": "fr"}`。响应状态 200，核对 `{"minimum_score": 1.0}`。
2. `publish-locale`（admin）提交 `{"edition": "edition7", "language": "fr", "minimum": 1, "threshold": 0.8}`。响应状态 200，核对 `{"edition": "edition7"}`。
3. `fair-lookup`（viewer）提交 `{"edition": "edition7", "phrase": "papier ondulé"}`。响应状态 200，核对 `{"mode": "translated"}`。
4. `retract-translation`（admin）提交 `{"term": "term1", "revision": 2}`。响应状态 200，核对 `{"revision": 3}`。
5. `fair-lookup`（viewer）提交 `{"edition": "edition7", "phrase": "papier ondule"}`。响应状态 200，核对 `{"reason": "regrade_locale"}`。
6. `publish-locale`（admin）提交 `{"edition": "new", "language": "fr", "minimum": 1, "threshold": 0.8}`。响应状态 409，核对 `{"error": "relevance_gate"}`。
7. `trial-open`（operator）提交 `{"group": "1", "language": "es", "query_phrase": "trama"}`。响应状态 200，核对 `{"count": 6}`。
8. `trial-sheet`（viewer）提交 `{"group": "1", "sheet": 1}`。响应状态 200，核对 `{"sheet_no": 1}`，并用返回的 `order` 与 `score` 核对开单时的上桌次序和标注。
9. `trial-open`（operator）用原组号、原单号重试。响应状态 200，核对 `{"reused": true}`，其余席位不移动。
