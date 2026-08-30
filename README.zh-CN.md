# SidecarSafe

**搬照片时，也把编辑记录完整带走。**

SidecarSafe 是一个只读、离线的命令行工具，用于在照片目录复制、批量改名、
去重、上云或迁移 NAS 之前审计 XMP/ACR 伴随文件关系。它识别 Lightroom 与
darktable 的不同命名规则、darktable 的编号重复版本，以及 Lightroom/Camera
Raw 新增的 ACR 重型编辑伴随文件；遇到一份侧车可能属于多张照片时，它会明确
阻断，而不是偷偷猜一个 RAW。

它不会读取照片像素、修改元数据、移动、重命名、删除或上传任何文件。

## 快速证明

需要 Python 3.11+ 和 uv：

```console
git clone https://github.com/KanadeK/sidecarsafe.git
cd sidecarsafe
uv sync --all-extras --locked

uv run sidecarsafe audit examples/clean-library --out clean-report
# PASS: 2 group(s), 0 error(s), 0 warning(s)

uv run sidecarsafe audit examples/blocked-library --out blocked-report
# BLOCKED: 5 group(s), 3 error(s), 2 warning(s)
```

第二条命令按设计返回退出码 `1`，但仍会生成完整证据：

- `inventory.json`：稳定 schema、分组、发现与摘要；
- `groups.csv`：每个原片与伴随文件的同搬运关系；疑似表格公式的单元格会加安全前缀；
- `copy-together.txt`：给人直接检查的分组与隔离清单；
- `report.html`：不含脚本、可离线打开的审计报告。

示例中的“照片”是明确标注的合成占位字节。SidecarSafe 不读取源文件内容，
因此它们仍走和真实照片目录相同的文件盘点与配对路径。

## 它解决什么

一张照片现在可能是一个文件家族：

```text
PORTRAIT.ARW
PORTRAIT.xmp   # 元数据与常规编辑
PORTRAIT.acr   # 新版 Adobe 工作流中的重型/AI 编辑数据
```

darktable 又使用另一套已公开的名字，并允许多个编辑版本：

```text
LAKE.CR3
LAKE.CR3.xmp
LAKE_01.CR3.xmp
```

普通文件管理器、云盘和通用去重工具并不知道它们必须一起走。更危险的是
`FRAME.ARW + FRAME.JPG + FRAME.xmp`：如果 XMP 里没有明确证据，任何自动选择
都可能把编辑记录配错照片。

问题来源、Adobe/darktable 官方规则、用户场景、代表性竞品和差异性边界见
[调研记录](docs/RESEARCH.md)。

## 使用自己的目录

```console
sidecarsafe audit D:\Photos\2026 --out D:\Audit\photos-2026
```

输出目录必须尚不存在。报告只保留相对路径，不保存照片内容、XMP 字段值、
EXIF、源目录绝对路径或照片哈希。

默认只有错误导致退出码 `1`，警告仍显示但不会阻断；“照片没有侧车”也不会被
武断解释成故障。需要更严格策略时：

```console
sidecarsafe audit Photos --out report --fail-on warning
sidecarsafe audit Edited-Raws --out report --require-sidecar
```

退出码：`0` 表示所选门禁通过，`1` 表示审计完成但应阻止迁移，`2` 表示输入、
参数或报告发布本身无效。

## 明确不做

- 不删除、改名、移动、复制、清洗或重写文件；
- 不读取像素、提取 EXIF、生成缩略图或判断编辑质量；
- 不声称“没有侧车就没有编辑”，因为目录外的 catalog 或嵌入元数据可能仍有状态；
- v0.1.0 不支持 DOP、PP3、COS、Apple Photos 或 Google Takeout JSON；
- 不声称能读取 ACR 内部归属，只报告文件名与 XMP 所能证明的关系。

每条规则、稳定发现码和修复路线见 [规则](docs/RULES.md) 与
[修复指南](docs/REPAIR.md)。

SidecarSafe 是迁移证据，不是备份。请保留可恢复备份，先处理未解析分组，按完整
家族搬运，最后在真正拥有这些编辑记录的 Lightroom/darktable 中验证目标目录。
