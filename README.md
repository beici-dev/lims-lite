# lims-lite

[![CI](https://github.com/beici-dev/lims-lite/actions/workflows/ci.yml/badge.svg)](https://github.com/beici-dev/lims-lite/actions/workflows/ci.yml)

> 一个只做记录的本地样品台账。

给单人或小团队用的最小 LIMS：样品登记、链式保管、仪器批次、测量、QC 汇总、导出。SQLite 单文件，零依赖。

## 隐私默认

样品坐标存在单独的表 `sample_location` 里，**导出时默认不含**，必须显式 `--include-location`。组内数据默认私有；文档中的坐标与地区名均为占位符，非真实样品位置。

## 用法

```bash
./lims init lab.db

./lims sample lab.db --id S-001 --kind clay --lat 0.0 --lon 0.0 --region EXAMPLE
./lims batch lab.db --instrument ICP-MS --standard "NIST 610" --operator me
./lims measure lab.db --sample S-001 --batch 1 --analyte Li --value 42 --unit ppm
./lims measure lab.db --sample S-001 --batch 1 --analyte Li --value 42.3 --unit ppm --qc crm
./lims custody lab.db --sample S-001 --action registered --actor me

./lims show lab.db --sample S-001
./lims qc lab.db
./lims export lab.db --out measurements.csv
```

## 数据表

| 表 | 内容 |
| --- | --- |
| `samples` | 样品号、类型、登记时间、存放位置、备注 |
| `sample_location` | 坐标与地区（默认不导出） |
| `batches` | 仪器、标准物质、操作者、开启时间 |
| `measurements` | 分析物、数值、单位、不确定度、检出限、QC 标志 |
| `custody` | 链式保管事件（动作、人、时间、备注） |

QC 标志：`ok` / `duplicate` / `blank` / `crm`。`lims qc` 按批次与分析物汇总计数，并给出标准物质（CRM）的均值与标准差。

## 非目标

- 不是 Web LIMS：没有用户系统、权限、审计日志、备份。
- 不管理文件附件与仪器原始数据。
- 不做统计检验，只做汇总。
- 不是数据库服务器：单文件，自己备份。

## 测试

```bash
python3 -m unittest discover -s tests -v
```

## 许可

代码 MIT。数据与文字 CC-BY-4.0。
