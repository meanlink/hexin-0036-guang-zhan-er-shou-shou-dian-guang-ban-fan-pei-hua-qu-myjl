# 光盏 · 二手手电光斑返配划区

在同一块测光板比较换件前后的光斑。找出环晕和边缘漏光的变化，确认实体配件可以安装后再销转库存。

岛堤二手照明整修台每周返修约二十支手电。出库卡会记配件编号，却时常遗漏试装朝向，同批导光杯也有不同外径。用手机拍墙面容易混入距离和曝光差异，评审时很难分辨是环晕变小，还是整个光斑一起变暗。系统把灯体尺寸、编号备件、测光板底板、试装角度和独立见证记录串起来，供整修台留下可核对的配件归属。灯体、夹具和光栅均为合成数据。

| 模块 | 工作动作 |
|---|---|
| 灯体与备件 | 登记座径和余深。每项试装锁定单个序列号，退回时将同一件翻回库存。 |
| 定距测光 | 在距屏 850 mm、采样间距 20 mm 的夹具上传 9×9 栅格；同一灯体的底图作为试装基准。 |
| NMF 分量与复座 | 分解基准和试装光栅的核心、环晕、漏光。结果不合格时更换卡位角度再拍。 |
| 独立复拍 | 主管从同一卡位重新采样，检查中心、外围和光斑重心是否复现。通过后备件和灯体同时完成签配。 |

## 本地启动

```sh
cp .env.example .env
docker compose config --quiet
docker compose up -d --build --wait
docker compose exec -T backend python -m scripts.seed_demo
```

网关为 `http://127.0.0.1:18385`，FastAPI 直连为 `19385`，本机 PostgreSQL 为 `17885`。请求结构见 `GET /openapi.json`。

```sh
ORIGIN=http://127.0.0.1:18385
TOKEN=$(curl -fsS "$ORIGIN/auth/login" -H 'Content-Type: application/json' \
  -d '{"username":"operator","password":"operator-hexin-demo"}' | python3 -c 'import json,sys;print(json.load(sys.stdin)["access_token"])')
curl -fsS "$ORIGIN/lamps" -H "Authorization: Bearer $TOKEN"
```

| 用户 | 演示密码 | 权限 |
|---|---|---|
| viewer | viewer-hexin-demo | 查询库存、底图、试装、分量和见证 |
| operator | operator-hexin-demo | 拍底图、试装占用库存、提交试装图、退件 |
| admin | admin-hexin-demo | 登记灯体和配件、维护校准图、独立重拍签配、协助退件、查看审计 |

## 整修台剧本

1. 09:00 工位取出 `LAMP-A17`，登记原灯出光栅格 `lamp-a17-original.csv`。对应夹具为 `WALL-850`。
2. 09:08 测安装槽为 24 mm，深 7 mm。`CUP-25-K` 的外径超差，`RING-24-D` 的装配余深不足。
3. 09:12 预留 `CUP-24-B`。另一支灯尝试占用该序列号会被拦截；试装完成前可将原件退回。
4. 09:25 试装拍摄 `cup-24b-detent-000.csv`，分量显示中心光通量损失。备件仍占用，等待复座。
5. 09:40 旋到 45° 卡位后拍摄，同一屏距下中心保留，两个外围分量下降。
6. 10:10 主管用同一卡位复拍，排队等待分量评分。第一次复拍中心亮度偏离超过 15%，记为 `discrepancy`；不改签配。再次拍同一卡位，评分通过后记为 `confirmed`。
7. 10:20 归档见证结果，库存和灯体转入 `paired`。发现试装不可用时，签配前可退回那件实物；退件后晚到的复拍记录归入 `discarded`，不会补签配。

## 分解与签配规则

每条 12 位栅格按行展开为 81 点。先减去夹具暗电平并截为非负，将校准样本按总亮度归一化。scikit-learn NMF 以随机种子 36 拟合三个基向量，按各标志样本组的均值做余弦匹配，统一命名为核心、环晕和漏光。然后用非负最小二乘投影同灯两张图，输出三个分量占比以及相对重建误差。记录参考 ID、卡位角、底图及候选图，可复算。

模型要求核心 2 格半径内的亮度保留至少 85%，整体重建相对误差不高于 0.22，重心偏离不超过 1.4 格。环晕或漏光至少下降 7.5 个百分点，另一项恶化不超过 2.5 个百分点。

复拍沿用该试装自身的参考基向量和底图，把复拍图单独投影到核心、环晕、漏光，再过同一套分量门槛；分量过关后再按外光和重心与已接受的试装图比较：中心亮度差不超过 15%、外围比例差不超过 6 个百分点、重心差不超过 0.45 格。一次复拍只由这两层判定——分量与光位——通过才签配。复拍与试装图一样排队评分，排队中的复拍不改动库存。差值超标时可以重新采样，底层判分失败的复拍会被丢弃且不阻止重拍。

签配与退件都以试装状态为准，两者并发时先落账者生效：先签配则灯体和备件转入 `paired`，先退件则备件立即回到 `stock`，复拍记录随后到账时归入 `discarded`，灯体保持 `unpaired`。

| 接口 | 用途 |
|---|---|
| `GET/POST /lamps`、`GET/POST /spares` | 登记或查阅编号实物 |
| `GET /bench-profiles`、`GET/POST /bench-profiles/{id}/references` | 查测光板和基向量标志样本 |
| `POST /lamps/{id}/baselines`、`GET /baselines/{id}` | 固定同灯底图 |
| `POST /lamps/{id}/fit-trials` | 检查座径和余深并预留备件 |
| `POST /fit-trials/{id}/attempts`、`GET /fit-attempts/{id}` | 提交试装图并查看分量 |
| `POST /fit-trials/{id}/witness`、`GET /witnesses/{id}` | 提交独立复拍并查分量、光位和签配结论 |
| `POST /fit-trials/{id}/return`、`GET /fit-trials/{id}` | 退件、看见证和卡位历史 |

角色定义和检查位于 `core/access.py`、`migrations/001_core.sql`、`scripts/seed_demo.py` 及路由。零件种类、灯体和库存状态见 `domain/contracts.py`、`domain/stock.py` 与 `migrations/010_optical_stock.sql`。卡位和拟合状态见 `domain/attempts.py`、`domain/trial_store.py`、`migrations/030_trial_inventory.sql`。分量命名见 `domain/nmf.py` 与 `migrations/020_bench_geometry.sql`。复拍排队、分量与光位判定见 `domain/witness.py`、`domain/fit_policy.py` 与 `migrations/050_witness_queue.sql`。

## 技术栈

| 项目 | 用途 |
|---|---|
| gateway | Nginx 转发 JSON API |
| backend | FastAPI、JWT、psycopg |
| worker | scikit-learn NMF、SciPy 非负最小二乘 |
| db | PostgreSQL 16 保存实物、光栅及见证 |
| redis | Worker 心跳 |
| `backend/domain/`、`backend/migrations/` | 业务模块和数据约束 |

本地改动使用 `docker compose up -d --build --wait` 重建。端口、JWT、种子开关见 `.env.example`。机外部署前更换开发凭据。重置演示卷用 `docker compose down -v --remove-orphans`。MIT License。
