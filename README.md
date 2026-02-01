# Fund Valuation Tool

一个用于基金实时估值、追踪和管理的 CLI 工具。

## 快速开始

```bash
python -m venv venv
source venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python main.py --help
```

## 常用命令

```bash
# 查询基金实时信息
python main.py search 161725

# 添加基金到监控
python main.py add 161725 "招商中证白酒"

# 查看所有监控基金
python main.py list

# 查看单只基金估值
python main.py valuation 161725

# 查看所有基金估值
python main.py valuation --all

# 创建组合并添加基金
python main.py portfolio create myportfolio
python main.py portfolio add myportfolio 161725 100
python main.py portfolio view myportfolio

# 查看历史数据
python main.py history 161725 --days 30

# 导出数据
python main.py export 161725 --format csv

# 启动调度器（后台）
python main.py scheduler start

# 前台运行调度器
python main.py scheduler start --foreground
```

## FAQ

### 为什么有时无法爬取？
基金站点可能限制频繁请求，建议调整 `.env` 中的缓存时间和重试次数。

### 如何修改数据库路径？
在 `.env` 中设置 `FUND_DB_PATH` 即可。
