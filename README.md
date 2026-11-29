# 一起创世吧~ · AI 漫剧与影视全自动创作工作站 (v10.0)

> **仓库说明（公开架构展示与密码学原创存证仓）**
> 为防止未经授权的商业盗版、换皮倒卖与算力云收费镜像打包，本项目的**完整生产引擎、64 套精调电影画风母词、27 份导演技能、六段式核心提示词与 13 套 ComfyUI 生产工作流**仅在作者 **GitHub Private 私有主库** 中维护，不对外开放完整可运行源码下载。
>
> 本公开仓库专门用于对外公示本项目的 **100% 独立自研技术架构底座、数据库设计规范、洁净室合规测试门禁** 以及全量 `249` 份源文件的 **[SHA-256 密码学原创存证账本 (`CLEANROOM_ATTESTATION.json`)](./CLEANROOM_ATTESTATION.json)**。

---

## 一、独立自研架构与洁净室合规存证（Clean-Room Attestation）

本项目系从零独立设计与手写实现的原创计算机软件系统，与任何基于 Node.js / Next.js / React 的第三方漫剧工具在语言运行时、数据库表结构、状态机模型与前端架构上完全不同：

| 维度 | 自研实现规格 | 实测合规存证指标 |
| --- | --- | --- |
| **后端与编排架构** | Python 3.12 标准库（`sqlite3` WAL、`urllib`、`wave`、`zipfile`）+ `FastAPI` + `Uvicorn` | 外部 `pip` 依赖仅 `fastapi / uvicorn / requests` 三项 |
| **前端工作台架构** | 零打包工具原生 Vanilla ES Modules + Apple Creator 语义化 CSS 设计令牌（[`style.css`](./src/web/static/style.css)） | 四主题令牌系统，零第三方 UI 组件库拷贝 |
| **数据库 Schema** | 独立设计的短剧多集分镜、锁脸锁声资产、非破坏性时间轴 EDL 与快照回滚表结构（[`db/schema.sql`](./db/schema.sql)） | 独立自研状态流转模型 |
| **全仓源码规模** | 私有主库共 `249` 个有效入库文件 / `75722` 行文本与源码 | 源码自有 `Copyright` 头覆盖率 **`98/98` (100%)** |
| **全仓密码学根哈希** | `merkle_root_sha256`: `6f006bb79e33b7cefc37b016be0e0609e304109ea6982cd3fdc201dc0c63166b` | 外部二进制 SHA-256 重合 **`0`** · 18字连续短语重合 **`0`** |

### 如何验证原创时间戳存证？
[`CLEANROOM_ATTESTATION.json`](./CLEANROOM_ATTESTATION.json) 记录了私有全量主库每一个文件的精确字节数、行数与 `SHA-256` 摘要，并由 GitHub 官方服务器记录不可篡改的公开提交时间。
- 哈希单向不可逆，外人无法借此还原或白嫖未公开的核心生产模块；
- 在任何平台审核、商业尽调或知识产权质证场景下，作者出示私有主库对应文件执行 `Get-FileHash <file> -Algorithm SHA256`（或 `sha256sum`），即可秒级验真文件一字未改且早于公开存证时间独立完成。

---

## 二、本公开仓公示的代表性自研底座文件

- [`CLEANROOM_ATTESTATION.json`](./CLEANROOM_ATTESTATION.json) — 私有全量主库 `249` 个文件的 SHA-256 密码学指纹账本与 Merkle 根摘要
- [`db/schema.sql`](./db/schema.sql) — 原创 SQLite 短剧工程核心表结构定义
- [`config.py`](./config.py) — 纯标准库 `.env` 解析、跨盘符多媒体工具动态探测与引擎配置底座
- [`docs/DESIGN_SYSTEM.md`](./docs/DESIGN_SYSTEM.md) & [`src/web/static/style.css`](./src/web/static/style.css) — 原生桌面级四主题色彩与排版令牌设计系统
- [`tests/test_v93_cleanroom_skills_and_h3_polish.py`](./tests/test_v93_cleanroom_skills_and_h3_polish.py) — 自动化洁净室零侵权 SHA-256 门禁测试样本
- [`LICENSE`](./LICENSE) & [`NOTICE`](./NOTICE) — `PolyForm Noncommercial License 1.0.0` 非商业许可协议与第三方开源组件/免费商用字体合规声明

---

## 三、完整版核心能力概览（私有主库维护）

1. **双主屏闭环创作（拍短剧主屏 + 轻量提示词写小说工坊）**：支持一句话脑洞扩写、提示词流式写小说去 AI 套话、百万字网文秒级切集与整本无人值守挂机拍剧。
2. **跨集锁脸锁声与 5 层视觉媒介防漂移硬锁**：64 套原创视觉画风归属五大渲染媒介家族，全链路双向剥离跨媒介污染词，杜绝 2D 动漫/水墨视频跑偏真人。
3. **单镜原生多机位零帧硬切与首尾双关键帧控镜**：支持 8~15s 分镜内 `[Shot 1] -> [Shot N] At MM:SS.mmm` 多视角硬切、3 位毫秒时间码无损缩放及 R2V / I2V / FLF2V 控镜路由。
4. **四象限多轨非线性剪辑台（Timeline EDL）与 EBU R128 声学母带**：支持 `Ctrl+B` 分割、`Q/W` 波纹快切、50 步 `Ctrl+Z` 无损撤销、纯标准库戏剧拟音合成器及 `Noto Sans SC` 秒级硬字幕烧录。

---

## 四、赞赏与支持（请作者喝杯咖啡）

如果本项目的架构思路对您的个人学习与创作研究有所启发，欢迎扫码请作者喝杯咖啡 ☕：

<p align="center">
  <img src="./docs/assets/wechat_appreciate.jpg" alt="微信赞赏码 · 一起创世吧~" width="260" />
</p>

> **免责说明**：扫码赞赏纯属个人无偿自愿支持行为，**不构成完整版源码交付，亦不附带任何商业使用授权、定制开发或技术售后承诺**。

---

## 五、许可协议与权利保留 (License)

本仓库公开内容遵循 **[PolyForm Noncommercial License 1.0.0](./LICENSE)**，完整版软件著作权归作者独立所有：
- **允许**：个人学习、学术研究与非商业技术交流（引用或分发公开样本须完整保留 `LICENSE` 与 [`NOTICE`](./NOTICE) 权利声明）。
- **严禁**：任何未经权利人书面许可的商业化使用、逆向套壳售卖、付费短剧代工或算力云镜像打包。

Copyright (c) 2026 a1628193992-collab (一起创世吧~ / Yiqi Chuangshi Studio). All rights reserved.
