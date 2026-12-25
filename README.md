# 企业合同档案管理系统（合同台账）

本地部署的企业合同档案管理系统：合同台账、原件归档、到期预警、数据统计、多用户权限，数据全部存在自己的电脑或服务器上，不依赖外部云服务。

当前版本：**v1.2.0**

- 后端：Python 3.11+ / FastAPI / SQLite
- 前端：Vue 3 / Element Plus / Vite
- 部署形态：Windows 安装包（自带运行时）、源码部署、Docker

## 功能一览

| 模块 | 说明 |
| --- | --- |
| 合同档案 | 卡片与表格两种浏览方式，按分类目录浏览，右侧展示所选合同摘要 |
| 新增 / 编辑合同 | 合同名称、合同分类、采购方式、经办部门、经办人、合作方、**所属公司**、**所属年份**为必填；「是否为招标」选“是”才显示招标/中标日期 |
| 所属公司 | 公司名称可自行维护（增删改），新增合同时从字典中选择 |
| 采购方式 | 采购方式字典可维护，改名后历史合同同步更新，被合同时无法删除 |
| 合作方 | 合作方档案维护，数量多时下拉框顶部提供搜索框按名称过滤 |
| 到期预警 | 按剩余天数筛选临近到期合同，可直接续签 |
| 数据统计 | 按月份、分类、状态、合作方统计数量与金额，支持导出 |
| 流水台账 | 记录新增、修改、续签、终止、归档、删除等操作 |
| 导出 | 导出全部 / 导出所选 Excel（含原件）/ 分享包 ZIP / 仅台账 Excel，四种导出列结构一致 |
| 用户与权限 | 超级管理员、档案管理员、普通员工三级权限 |
| 系统设置 | 查看访问地址、导出备份、还原备份、清空业务数据（保留登录用户）、操作日志 |

### 界面截图

截图使用演示数据。

![合同工作台](docs/screenshots/01-dashboard.png)

![合同档案与分类目录](docs/screenshots/02-contract-cards.png)

![到期预警与续签](docs/screenshots/03-expiry-alerts.png)

![勾选合同导出](docs/screenshots/04-contract-export.png)

![合同原件管理](docs/screenshots/05-contract-originals.png)

## 项目结构

```
contract-ledger/
├── repo/
│   ├── backend/                # FastAPI 后端
│   │   ├── app/
│   │   │   ├── routers/        # 接口路由
│   │   │   ├── models/         # 数据模型
│   │   │   ├── utils/          # 导出、备份、权限等工具
│   │   │   ├── database.py     # 数据库与数据目录
│   │   │   ├── schema.py       # 建表与迁移
│   │   │   └── config.py       # 站点配置（site.ini）
│   │   ├── main.py             # 应用入口
│   │   └── requirements.txt
│   ├── frontend/               # Vue 3 前端
│   │   ├── src/
│   │   ├── package.json
│   │   └── vite.config.js
│   └── db/
│       ├── init_db.py          # 手工初始化脚本（后端启动时也会自动建表）
│       └── （运行后生成）contract_management.db / uploads / backup
├── windows/                    # 早期打包脚本
├── docs/screenshots/           # README 截图
├── Dockerfile
├── 启动合同台账.bat            # Windows 开发/免安装启动
├── 启动合同台账.ps1
└── README.md
```

> 数据库、上传的原件、备份目录都在 `.gitignore` 中，不会进入仓库。

## 部署方法

### 方式一：Windows 安装包（推荐给最终用户）

1. 到 Releases 下载 `ContractLedger-Setup-1.2.0-x64.exe`：<https://github.com/YDhome/hetongxitong/releases/latest>。
2. 双击运行，安装向导中：
   - **选择安装位置**：可改为 D 盘等任意目录；
   - **局域网访问地址**：填写本机局域网 IP（`ipconfig` 查看）与端口（默认 8000），例如 `192.168.1.50` + `8000`。
3. 安装完成后，双击桌面「合同台账管理系统」，浏览器会自动打开 `http://IP:端口`。
4. 首次启动会在安装目录下自动生成 `db/contract_management.db` 与上传目录。

安装包自带便携 Python 运行时，目标机器无需安装 Python 和 Node.js。

### 方式二：源码部署（Windows / Linux 通用）

```bash
git clone https://github.com/YDhome/hetongxitong.git
cd hetongxitong

# 1) 安装后端依赖
cd repo/backend
python -m venv .venv
# Windows: .venv\Scripts\activate    Linux/macOS: source .venv/bin/activate
pip install -r requirements.txt

# 2) 安装并构建前端
cd ../frontend
npm install
npm run build          # 产物在 repo/frontend/dist

# 3) 启动后端（会同时提供前端页面）
cd ../backend
uvicorn main:app --host 0.0.0.0 --port 8000
```

访问 `http://localhost:8000`。数据库在后端首次启动时自动创建，默认账号见下文。

可用的环境变量：

| 变量 | 作用 | 默认值 |
| --- | --- | --- |
| `CONTRACT_LEDGER_DATA_DIR` | 数据目录（数据库、uploads、backup） | `repo/db` |
| `CONTRACT_LEDGER_FRONTEND_DIR` | 前端构建产物目录 | `/app/frontend` 或 `repo/frontend/dist` |
| `CONTRACT_LEDGER_SITE_CONFIG` | 站点配置文件路径（`site.ini`） | 安装目录 `config/site.ini` |
| `SECRET_KEY` | JWT 签名密钥，生产环境务必固定 | 每次启动随机生成 |

Windows 下也可双击根目录 `启动合同台账.bat`（或右键运行 `启动合同台账.ps1`）：脚本会优先使用自带的便携运行时 `.build\py312\python.exe`，没有则调用系统 `python`，默认端口 8000，启动后自动打开浏览器。

### 方式三：Docker

```bash
docker build -t contract-ledger .
docker run -d --name contract-ledger \
  -p 8000:8000 \
  -e SECRET_KEY=请替换为随机长字符串 \
  -v contract_db:/app/db \
  -v contract_uploads:/app/backend/uploads \
  contract-ledger
```

访问 `http://localhost:8000`。`/app/db` 存数据库与备份，`/app/backend/uploads` 存上传原件，两个卷都要持久化。

### 局域网内其他电脑访问

1. 服务器端用 `--host 0.0.0.0` 启动（安装包与上面的命令默认如此）。
2. 放行防火墙端口：
   ```powershell
   netsh advfirewall firewall add rule name="合同台账8000" dir=in action=allow protocol=TCP localport=8000
   ```
3. 其他电脑浏览器访问 `http://服务器IP:8000`。

## 使用方法

### 1. 登录与账号

| 用户名 | 初始密码 | 角色 | 权限 |
| --- | --- | --- | --- |
| admin | admin123 | 超级管理员 | 全部功能，含用户管理、系统设置 |
| archiver | archiver123 | 档案管理员 | 合同档案维护、导入导出 |
| employee | emp123 | 普通员工 | 查阅合同与统计 |

**首次登录后请立即在「系统设置 / 个人中心」修改密码。**

### 2. 录入合同

「合同档案 → 新增合同」，带红色 `*` 的都是必填：合同名称、采购方式、经办部门、经办人、合同分类、合作方、所属公司、所属年份。

- 「合同编号」选填；「档案编号」按你们的编号规则填写。
- 「是否为招标」默认“否”，选择“是”后才出现招标日期、中标日期。
- 电子档支持 Word（.doc/.docx），扫描件支持 PDF，均可多选上传。

### 3. 查找与筛选

- 顶部搜索框按合同名称模糊搜索（Ctrl K 聚焦）。
- 「筛选」面板可按合同分类、合作方、采购方式、经办部门、经办人、所属年份、所属公司、状态组合筛选。
- 合作方较多时，下拉框顶部有搜索框，直接输入名称过滤。

### 4. 导出

| 入口 | 适用场景 | 说明 |
| --- | --- | --- |
| 导出全部 | 交报表、做盘点 | 按当前筛选范围导出全部合同，含所属公司、所属年份、内容描述 |
| 导出所选 Excel（含原件） | 用 Excel 打开并直接看原件 | 一个工作簿两张表：台账 + 合同原件（图标双击打开） |
| 分享包 ZIP（台账和原件） | 微信/WPS 转发 | 压缩包内含台账 Excel 和原件文件夹，双击“打开原件”即可 |
| 仅台账 Excel | 只要清单 | 单张表，无原件链接 |

四种导出的台账列完全一致：序号、合同编号、档案编号、合同名称、合同分类、合作方、所属公司、采购方式、经办部门、经办人、招标日期、中标日期、签约金额、签约日期、到期日期、所属年份、状态、内容描述、创建时间（选中导出另附备注、原件文件名）。

### 5. 备份与还原

- 备份：「系统设置 → 数据备份 → 导出备份 ZIP」，包含数据库、电子档、扫描件、历史附件。
- 还原：「系统设置 → 还原数据」，选择备份 ZIP，确认后覆盖当前数据并自动退出登录。
- 换电脑迁移：旧机导出备份 → 新机安装后还原。

### 6. 到期与续签

「到期预警」按剩余天数筛选，可直接对某份合同「续签」，填写新的到期日期；「流水台账」可追溯每次操作。

## 注意事项

1. **数据安全**：`repo/db/contract_management.db` 与 `repo/db/uploads` 是全部业务数据，请纳入日常备份，且不要提交到任何公开仓库（本仓库的 `.gitignore` 已排除）。
2. **修改默认密码**：三个初始账号是公开的，部署后第一时间改密码，或删除不用的账号。
3. **固定 SECRET_KEY**：不设置时每次重启都会重新生成，已登录用户会被强制退出。生产环境请通过环境变量固定：
   ```bash
   # Linux/macOS
   export SECRET_KEY=$(python -c "import secrets;print(secrets.token_urlsafe(48))")
   ```
4. **端口与防火墙**：局域网访问要放行对应 TCP 端口；IP 变化后需同步修改 `config/site.ini` 或在安装时重填。
5. **上传附件**：单份合同可挂多份 Word/PDF；原件缺失会导致“导出所选（含原件）”失败并提示具体文件，请先在合同详情中核对。
6. **查看内置原件**：含原件的工作簿需要 Excel 或 WPS 才能双击图标打开，网页版 Office 不支持 OLE 对象，请改用分享包 ZIP。
7. **升级**：安装包覆盖安装会保留 `db` 数据；源码部署升级前先做一次备份，后端启动时会自动执行必要的表结构迁移。
8. **反向代理**：如需用 Nginx 暴露公网，请务必配置 HTTPS、限制来源 IP，并设置 `SECRET_KEY`；系统本身面向内网使用，不建议直接暴露到公网。
9. **浏览器**：推荐 Chrome / Edge 最新版；导出大文件时请保持页面不关闭直到下载开始。

## API 文档

服务启动后：

- Swagger UI：`http://localhost:8000/docs`
- ReDoc：`http://localhost:8000/redoc`
- 健康检查：`http://localhost:8000/api/health`

## 许可证

MIT License
