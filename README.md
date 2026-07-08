# DataCenter Monitor - 数据中心运行监控大屏

DataCenter Monitor 是一套公开开源的数据中心运行监控可视化方案，基于 Data 目录下的静态数据文件进行加工处理，存入 MySQL 后通过前端大屏实时展示。

<p align="center">
  <img src="https://raw.githubusercontent.com/wtyjsj/DataCenterMonitor/main/frontend/public/DataCenter.png" alt="数据中心监控大屏" style="max-width: 100%; border-radius: 8px; border: 1px solid rgba(255,255,255,0.15);">
  <br>
  <em>图：数据中心运行监控大屏效果</em>
</p>

## 数据来源

项目仅对 `Data/` 目录下的原始数据文件进行只读访问：

| 文件 | 说明 | 记录数 |
|------|------|--------|
| `host_detail.dat` | 主机详细信息 | 20 台 |
| `mod_detail.dat` | 指标定义和单位 | 55 个指标 |
| `disk_tsar.dat` | 磁盘时序指标 | 12,000 条 |
| `pref_tsar.dat` | 通用性能时序指标 | 67,200 条 |

## 架构设计

```
┌─────────────────────────────────────────────────────────────┐
│                        前端大屏 (index.html)                  │
│  ECharts 可视化  ←  REST API  ←  FastAPI 后端服务             │
│                       (FastAPI + SQLAlchemy)                │
├─────────────────────────────────────────────────────────────┤
│                      MySQL 数据库                            │
│  host_detail / mod_detail / disk_tsar / pref_tsar           │
├─────────────────────────────────────────────────────────────┤
│                    ETL 加工 (scripts/etl_to_mysql.py)        │
│           从 Data/*.dat 读入，清洗转换，写入 MySQL            │
└─────────────────────────────────────────────────────────────┘
```

## 快速开始

### 方式一：Docker Compose（推荐）

1. 安装 Docker & Docker Compose
2. 进入项目根目录执行：

```bash
docker compose up --build -d
```

3. 执行 ETL 导入数据：

```bash
docker compose exec backend python scripts/etl_to_mysql.py
```

4. 访问 http://localhost:8000 查看大屏

### 方式二：本地 Python 运行

1. 安装 MySQL 8.0 并创建数据库：

```sql
SOURCE scripts/init_db.sql;
```

或手动执行：
```powershell
mysql -u root -p -e "CREATE DATABASE IF NOT EXISTS dc_monitor CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci; CREATE USER IF NOT EXISTS 'dcuser'@'localhost' IDENTIFIED BY 'dcpass'; GRANT ALL PRIVILEGES ON dc_monitor.* TO 'dcuser'@'localhost'; FLUSH PRIVILEGES;"
mysql -u dcuser -pdcpass dc_monitor < scripts/init_db.sql
```

2. 安装 Python 依赖：

```bash
pip install -r requirements.txt
```

3. 执行 ETL 将 Data 数据导入 MySQL：

```bash
python scripts/etl_to_mysql.py
```

4. 启动后端服务：

```bash
python -m backend.main
```

5. 浏览器打开 http://localhost:8000

## 环境变量

| 变量 | 说明 | 默认值 |
|------|------|--------|
| `DATABASE_URL` | MySQL 连接地址 | `mysql+pymysql://dcuser:dcpass@localhost:3306/dc_monitor` |
| `PORT` | 服务端口 | `8000` |

## Docker 容器管理

```powershell
# 查看运行状态
docker compose ps

# 查看日志
docker compose logs -f

# 进入 backend 容器
docker compose exec backend bash

# 进入 MySQL 容器
docker compose exec mysql bash

# 停止服务
docker compose down

# 停止并删除数据卷
docker compose down -v
```

## 数据库连接信息

| 配置项 | 值 |
|--------|-----|
| Host | localhost |
| Port | 3306 |
| User | dcuser |
| Password | dcpass |
| Database | dc_monitor |

查看数据库：
```powershell
docker compose exec mysql mysql -u dcuser -pdcpass dc_monitor -e "SHOW TABLES;"
```

## API 接口

| 路径 | 方法 | 说明 |
|------|------|------|
| `/api/health` | GET | 健康检查 |
| `/api/overview` | GET | 全局概览指标 |
| `/api/hosts` | GET | 主机列表 |
| `/api/hosts/top` | GET | 指标排名（metric, limit） |
| `/api/hosts/distribution` | GET | 主机维度分布 |
| `/api/metrics/list` | GET | 指标列表 |
| `/api/metrics/timeseries` | GET | 单指标时序（mod, period） |
| `/api/metrics/cpu` | GET | CPU 历史趋势 |
| `/api/metrics/memory` | GET | 内存历史趋势 |
| `/api/metrics/load` | GET | 负载历史趋势 |
| `/api/metrics/disk` | GET | 磁盘历史趋势 |
| `/api/metrics/distribution` | GET | 指标标签分布 |

## 数据库表结构

### host_detail
主机静态信息表。

| 字段 | 类型 | 说明 |
|------|------|------|
| hostid | VARCHAR(32) | 主键 |
| hostname | VARCHAR(128) | 主机名 |
| owner | VARCHAR(64) | 负责人 |
| model | VARCHAR(64) | 服务器型号 |
| location1 | VARCHAR(64) | 机房 |
| location2 | VARCHAR(64) | 机柜 |

### mod_detail
指标定义表。

| 字段 | 类型 | 说明 |
|------|------|------|
| mod | VARCHAR(32) | 主键，指标名 |
| type | VARCHAR(16) | 类型（pref/disk） |
| desc | VARCHAR(128) | 中文描述 |
| unit | VARCHAR(32) | 单位 |
| tag | VARCHAR(64) | 指标标签分组 |

### disk_tsar
磁盘性能时序表。

| 字段 | 类型 | 说明 |
|------|------|------|
| id | BIGINT | 自增主键 |
| ts | BIGINT | 时间戳（毫秒） |
| hostid | VARCHAR(32) | 外键 |
| type | VARCHAR(16) | 固定值 disk |
| mod | VARCHAR(32) | 指标名 |
| value | DOUBLE | 观测值 |
| tag | VARCHAR(64) | 标签 |
| dt | DATETIME | 生成列，北京时间 |

### pref_tsar
通用性能时序表。

| 字段 | 类型 | 说明 |
|------|------|------|
| id | BIGINT | 自增主键 |
| ts | BIGINT | 时间戳（毫秒） |
| hostid | VARCHAR(32) | 外键 |
| type | VARCHAR(16) | 固定值 pref |
| mod | VARCHAR(32) | 指标名 |
| value | DOUBLE | 观测值 |
| tag | VARCHAR(64) | 标签 |
| dt | DATETIME | 生成列，北京时间 |

## 数据维护约定

> **重要**：除查看外，项目后续所有维护和扩展操作均不可修改 `Data/` 目录下的原始数据文件。如需新增指标或主机，请在数据库层面通过数据 ETL 或 API 扩展实现。

### 更新数据

```powershell
# 将新 .dat 文件放入 Data/ 目录后，重新执行 ETL
docker compose exec backend python scripts/etl_to_mysql.py --reset
```

## 贡献指南

欢迎提交 Issue 和 Pull Request！

1. Fork 本仓库
2. 创建特性分支 `git checkout -b feature/your-feature`
3. 提交更改 `git commit -m 'feat: add some feature'`
4. 推送分支 `git push origin feature/your-feature`
5. 创建 Pull Request

## 开源协议

[MIT](./LICENSE)

## 致谢

感谢所有为本项目贡献代码和灵感的开发者。
