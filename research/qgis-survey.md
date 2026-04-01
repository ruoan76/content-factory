# QGIS 项目调研报告

**调研时间**: 2026-03-31  
**官方仓库**: https://github.com/qgis/QGIS  
**版本**: 活跃开发中 (2026-04-01 最新提交)

---

## 📌 核心发现

**QGIS** 是一款免费、开源、跨平台的**地理信息系统 (GIS)** 软件，支持 Linux、Windows 和 macOS。作为 OSGeo (Open Source Geospatial Foundation) 基金会项目，QGIS 是地理空间领域最流行的开源桌面 GIS 应用。

### 项目概况

| 指标 | 数据 |
|------|------|
| **Stars** | 13,523 ⭐ |
| **Forks** | 3,393 |
| **语言** | C++ (核心) + Python (插件/API) |
| **创建** | 2011-05-02 (近 15 年历史) |
| **License** | GNU GPL v2 或更高版本 |
| **官网** | https://qgis.org |
| **OpenSSF 最佳实践** | ✅ 认证 |
| **OpenSSF 安全评分** | ✅ 认证 |

**核心定位**:
> "QGIS is a full-featured, user-friendly, free-and-open-source (FOSS) geographical information system (GIS) that runs on Unix platforms, Windows, and MacOS."

---

## 🎯 核心特性

### 1. 灵活强大的空间数据管理

**支持的数据类型**:
| 类型 | 支持格式 |
|------|----------|
| **栅格 (Raster)** | GeoPackage, GeoTIFF, GRASS, ArcInfo, ERDAS Imagine, SDTS, WMS, WCS, PostgreSQL/PostGIS 等 |
| **矢量 (Vector)** | GeoPackage, ESRI Shapefile, GRASS, SpatiaLite, PostgreSQL/PostGIS, MSSQL, Oracle, WFS, Vector Tiles 等 |
| **网格 (Mesh)** | NetCDF, GRIB, 2DM 等 (MDAL 支持) |
| **点云 (Point Cloud)** | LAS/LAZ, EPT 数据集 |

**核心能力**:
- 统一数据模型和浏览器界面
- 本地文件、空间数据库、Web 服务统一访问
- 可视化/数值数字化和编辑
- 栅格和矢量数据地理配准
- 坐标系 (CRS) 动态投影
- Nominatim (OpenStreetMap) 地理编码
- 时间/时序数据支持

---

### 2. 精美的地图制图

**制图功能**:
- 2D 和 3D 渲染选项丰富
- 符号化、标注、图例精细控制
- 支持 KML、TAB、Mapbox-GL 样式矢量瓦片
- 几乎完全复制 ESRI 专有软件的符号化选项
- 数据定义覆盖、混合模式、绘制效果
- **500+ 内置色带** (cpt-city, ColorBrewer 等)
- QGIS Atlas 和 Reports 自动生成多张地图
- 高程剖面图显示和导出
- 输出到打印机、图像、PDF、SVG
- 几何生成器实时增强渲染
- 包容性地图制作预览模式 (单色、色盲)

**示例作品**:
- 波哥大地图 (星空风格): https://flic.kr/p/2jFfGJP
- QGIS 地图展示 Flickr 群组: https://www.flickr.com/groups/2244553@N22/pool/

---

### 3. 高级稳健的地理空间分析

**分析能力**:
- **200+ 原生处理算法**
- **1000+ 处理算法** 通过 GDAL, SAGA, GRASS, OrfeoToolbox 等提供者
- 地理空间数据库引擎 (过滤器、连接、关系、表单)
- 地理空间查询和地理处理结果即时可视化
- 模型设计器和批处理

**示例应用**:
- 出行等时线分析 (网络分析)
- 模型设计器可视化工作流
- 空间统计和插值
- 地形分析 (坡度、坡向、山体阴影)
- 水文分析 (流域、河流网络)

---

### 4. 强大的定制和扩展性

**扩展能力**:
- 完全可定制的用户体验
- 丰富的**表达式引擎**
- **插件生态系统**: https://plugins.qgis.org/
- 样式管理器和 QGIS 样式中心
- **Python (PyQGIS) 和 C++ API**

**插件类型**:
- 数据连接器
- 数字化辅助工具
- 高级分析和图表工具
- 野外数据采集
- ESRI 样式文件转换
- 等等...

---

### 5. QGIS Server

**无头地图服务器**:
- 运行于 Linux、macOS、Windows 或 Docker 容器
- 与 QGIS 桌面共享相同代码库
- 行业标准协议：WMS、WFS、WFS3/OGC API for Features、WCS
- 兼容任何 Web 服务器 (Apache, nginx 等) 或独立运行
- 最佳打印支持
- Python 脚本完全定制

---

## 🏗️ QGIS 生态系统

### 核心仓库

| 仓库 | Stars | 语言 | 描述 |
|------|-------|------|------|
| **QGIS** | 13,523 | C++ | 主仓库，桌面 GIS 应用 |
| **QGIS-Documentation** | 578 | Python | 官方文档 |
| **QField** | 1,160 | C++ | 移动端触摸优化界面 |
| **qwc2** | 348 | JavaScript | QGIS Web 客户端 |
| **qgis2web** | 686 | JavaScript | 导出为 OpenLayers/Leaflet 网页 |
| **Qgis2threejs** | 581 | JavaScript | 3D 地图可视化和 Web 导出 |
| **qgis-earthengine-examples** | 968 | Python | 300+ Google Earth Engine 示例 |
| **qgis-earthengine-plugin** | 502 | Python | Google Earth Engine 集成插件 |
| **TimeManager** | 181 | Python | 时间管理器插件 |
| **qgis_mcp** | 879 | Python | **MCP 集成 (LLM 控制 QGIS)** ⭐ |

---

### 重点生态项目详解

#### 1. QField ⭐1,160
**移动端 GIS 解决方案**

- **定位**: 触摸优化的 QGIS 野外界面
- **平台**: Android, iOS, Linux, macOS, Windows
- **核心功能**:
  - 完全离线工作
  - 与 QFieldCloud 平台无缝同步
  - 野外到办公室协作工作流
- **认证**: Digital Public Good (数字公共产品)
- **官网**: https://qfield.org
- **文档**: https://docs.qfield.org/

**获取方式**:
- Google Play
- Microsoft Store
- App Store
- Linux/macOS 直接下载

---

#### 2. qgis_mcp ⭐879 (2025-03 创建)
**LLM × QGIS 集成 (Model Context Protocol)**

**核心功能**:
- 通过 MCP 连接 Claude AI 到 QGIS
- 双向通信 (Socket 服务器)
- 项目创建/加载/保存
- 图层管理 (矢量/栅格)
- 处理算法执行
- **任意 Python 代码执行** (PyQGIS)

**组件架构**:
```
┌─────────────────┐     MCP      ┌─────────────────┐
│   Claude AI     │ ◄──────────► │   MCP Server    │
│   (Desktop)     │              │  (Python)       │
└─────────────────┘              └────────┬────────┘
                                          │ Socket
                                          ▼
                                 ┌─────────────────┐
                                 │  QGIS Plugin    │
                                 │  (Socket Server)│
                                 └─────────────────┘
```

**可用工具**:
| 工具 | 描述 |
|------|------|
| `ping` | 检查服务器连接 |
| `get_qgis_info` | 获取 QGIS 安装信息 |
| `load_project` | 加载 QGIS 项目 |
| `create_new_project` | 创建新项目 |
| `add_vector_layer` | 添加矢量图层 |
| `add_raster_layer` | 添加栅格图层 |
| `get_layers` | 获取所有图层 |
| `remove_layer` | 移除图层 |
| `zoom_to_layer` | 缩放到图层 |
| `get_layer_features` | 获取图层要素 |
| `execute_processing` | 执行处理算法 |
| `save_project` | 保存项目 |
| `render_map` | 渲染地图为图像 |
| `execute_code` | 执行任意 PyQGIS 代码 |

**示例工作流**:
```
1. Ping 检查连接
2. 创建新项目并保存
3. 加载矢量图层 (如行政区)
4. 加载栅格图层 (如遥感影像)
5. 缩放到图层
6. 执行质心算法
7. 执行代码创建分级统计图
8. 渲染地图
9. 保存项目
```

**安装要求**:
- QGIS 3.x (测试于 3.22)
- Claude Desktop
- Python 3.10+
- uv 包管理器

**链接**: https://github.com/jjsantos01/qgis_mcp

---

#### 3. qgis-earthengine-examples ⭐968
**Google Earth Engine 集成**

- **300+ Python 示例**
- 在 QGIS 中使用 Google Earth Engine
- 遥感影像处理和分析
- 时间序列分析
- 土地覆盖分类

**链接**: https://github.com/giswqs/qgis-earthengine-examples

---

#### 4. qgis2web ⭐686
**Web 地图导出插件**

- 导出 QGIS 项目为 OpenLayers 或 Leaflet 网页
- **无需服务器端软件**
- 保持 QGIS 样式和符号化
- 离线可用

**链接**: https://github.com/qgis2web/qgis2web

---

#### 5. Qgis2threejs ⭐581
**3D 地图可视化**

- 3D 地图可视化
- Web 导出
- 地形和建筑物 3D 展示
- 交互式 3D 场景

**链接**: https://github.com/minorua/Qgis2threejs

---

## 🚀 快速开始

### 安装 QGIS

**官方下载**: https://www.qgis.org/en/site/forusers/download.html

**版本类型**:
| 版本 | 描述 | 适用场景 |
|------|------|----------|
| **LTR (Long Term Release)** | 长期支持版 | 生产环境、企业部署 |
| **LR (Latest Release)** | 最新正式版 | 需要新功能的用户 |
| **Nightly** | 开发版 | 测试和贡献者 |

**包管理器安装**:
```bash
# Ubuntu/Debian
sudo add-apt-repository ppa:ubuntugis/ppa
sudo apt update
sudo apt install qgis qgis-plugin-grass

# macOS (Homebrew)
brew install --cask qgis

# Windows
# 下载 MSI 安装程序从 qgis.org
```

### Docker 部署
```bash
docker run --rm -it -p 8080:8080 qgis/qgis:latest
```

### PyQGIS 开发入门

```python
from qgis.core import *
from qgis.utils import iface

# 初始化 QGIS
QgsApplication.setPrefixPath("/path/to/qgis", True)
qgs = QgsApplication([], False)
qgs.initQgis()

# 加载项目
project = QgsProject.instance()
project.read("/path/to/project.qgz")

# 添加矢量图层
layer = QgsVectorLayer("/path/to/shapefile.shp", "My Layer", "ogr")
if layer.isValid():
    QgsProject.instance().addMapLayer(layer)
else:
    print("Layer failed to load!")

# 执行处理算法
import processing
result = processing.run("native:centroid", {
    'INPUT': layer,
    'OUTPUT': 'memory:'
})

# 退出
qgs.exitQgis()
```

---

## 🌟 插件生态系统

### 官方插件库
**https://plugins.qgis.org/**

**热门插件分类**:
| 分类 | 插件示例 |
|------|----------|
| **数据连接器** | QuickOSM, Google Earth Engine, ArcGIS REST |
| **分析工具** | Processing Toolbox, SAGA, GRASS |
| **制图** | QGIS2web, Qgis2threejs, TimeManager |
| **编辑** | Digitizing Tools, Topology Checker |
| **野外采集** | QFieldSync, Mergin Maps |
| **开发辅助** | Plugin Builder, QGIS Resource Sharing |

### 插件开发
**工具**: QGIS Plugin Builder
**语言**: Python (PyQGIS)
**文档**: https://docs.qgis.org/latest/en/docs/pyqgis_developer_cookbook/

**基本结构**:
```
my_plugin/
├── __init__.py
├── my_plugin.py
├── my_plugin_dialog.py
├── my_plugin_dialog_base.ui
├── metadata.txt
└── resources.qrc
```

---

## 📚 学习资源

### 官方文档
| 文档 | 链接 |
|------|------|
| **培训手册** | https://docs.qgis.org/latest/en/docs/training_manual/ |
| **用户指南** | https://docs.qgis.org/latest/en/docs/user_manual/ |
| **服务器指南** | https://docs.qgis.org/latest/en/docs/server_manual/ |
| **PyQGIS 手册** | https://docs.qgis.org/latest/en/docs/pyqgis_developer_cookbook/ |
| **PyQGIS API** | https://qgis.org/pyqgis/ |
| **C++ API** | https://qgis.org/api/ |
| **开发者指南** | https://docs.qgis.org/latest/en/docs/developers_guide/ |
| **可视化变更日志** | https://qgis.org/project/visual-changelogs/ |

### 社区资源
| 资源 | 链接 |
|------|------|
| **QGIS 社区网站** | https://qgis.org |
| **邮件列表** | https://lists.osgeo.org/mailman/listinfo/qgis-user |
| **IRC/Matrix** | #qgis on irc.libera.chat / #qgis:osgeo.org |
| **GIS StackExchange** | https://gis.stackexchange.com/ |
| **Reddit** | https://www.reddit.com/r/QGIS/ |
| **Flickr 地图展示** | https://www.flickr.com/groups/2244553@N22/pool/ |

---

## 💡 关键洞察

### 1. QGIS 的设计哲学
```text
→ 免费开源 (GPL v2+)
→ 跨平台 (Linux/Windows/macOS)
→ 用户友好 (GUI + 专业功能)
→ 可扩展 (Python/C++ API + 插件)
→ 社区驱动 (OSGeo 基金会)
```

### 2. 地理空间软件栈层次
```
┌─────────────────────────────────────┐
│     应用层 (QGIS Desktop/Server)    │
├─────────────────────────────────────┤
│     插件层 (Python/C++ 插件)        │
├─────────────────────────────────────┤
│     脚本层 (PyQGIS/表达式)          │
├─────────────────────────────────────┤
│     处理层 (GDAL/SAGA/GRASS)        │
├─────────────────────────────────────┤
│     数据层 (矢量/栅格/网格/点云)    │
└─────────────────────────────────────┘
```

### 3. 与 AI/Agent 框架的关联

**qgis_mcp 项目** (⭐879, 2025-03 创建) 展示了 QGIS 与 AI 的结合:

| 特性 | 描述 |
|------|------|
| **MCP 集成** | Model Context Protocol 连接 Claude AI |
| **双向通信** | Socket 服务器实现实时控制 |
| **代码执行** | 任意 PyQGIS 代码执行 |
| **工作流自动化** | 从项目创建到地图渲染全流程 |

**潜在应用**:
- LLM 辅助 GIS 分析
- 自然语言查询空间数据
- 自动化地图制作
- AI 辅助空间建模

---

## 🎯 与用户项目的关联

### 你的三个数据分析工具

| 工具 | QGIS 整合建议 |
|------|--------------|
| **智能分析报告工具** | 集成 QGIS Server 生成空间分析报告，使用 PyQGIS 自动化地图渲染 |
| **Small Agent 工具** | 借鉴 qgis_mcp 的 MCP 架构，为数据分析工具添加 LLM 控制接口 |
| **Open Manuals 工具** | 参考 QGIS 文档体系 (用户指南 + 培训手册 + API 文档) |

### 技术借鉴

1. **MCP 集成模式**: qgis_mcp 项目展示了如何将专业软件 (QGIS) 与 LLM 集成
   - Socket 服务器架构
   - 工具化命令暴露
   - 安全代码执行

2. **插件生态系统**:
   - 官方插件库 (plugins.qgis.org)
   - 样式中心 (plugins.qgis.org/styles/)
   - 插件开发模板 (Plugin Builder)

3. **文档体系**:
   - 多层次文档 (培训/用户/开发者/API)
   - 可视化变更日志
   - 社区贡献文档

4. **跨平台部署**:
   - Docker 容器化
   - 包管理器支持 (apt, brew)
   - 桌面应用 + 服务器模式

### 潜在整合方向

#### 1. 空间数据分析增强
- 使用 QGIS 处理地理空间数据
- PyQGIS 脚本集成到数据分析流程
- QGIS Server 提供地图服务

#### 2. MCP 架构借鉴
```
参考 qgis_mcp 架构:
┌─────────────┐     MCP      ┌─────────────┐
│  LLM/Claude │ ◄──────────► │ MCP Server  │
└─────────────┘              └──────┬──────┘
                                    │
                                    ▼
                           ┌─────────────┐
                           │ 你的工具     │
                           │ (插件/API)  │
                           └─────────────┘
```

#### 3. 插件市场模式
- 为你的数据分析工具创建插件市场
- 用户贡献分析模块/可视化模板
- 官方认证 + 社区贡献双轨制

#### 4. 文档和培训
- 建立类似 QGIS 的多层次文档体系
- 创建交互式培训材料 (Jupyter Notebook)
- 可视化变更日志展示产品演进

---

## 📊 项目数据总览

| 指标 | 数值 |
|------|------|
| **主仓库 Stars** | 13,523 |
| **生态系统总 Stars** | ~19,000+ |
| **总 Forks** | ~6,000+ |
| **创建时间** | 2011-05-02 |
| **运营时间** | 近 15 年 |
| **License** | GPL v2+ |
| **OpenSSF 认证** | ✅ 最佳实践 + 安全评分 |
| **Digital Public Good** | ✅ QField 认证 |
| **插件数量** | 1,000+ (plugins.qgis.org) |
| **处理算法** | 1,200+ (原生 + 提供者) |

---

## 🔗 资源汇总

### 官方资源
- **官网**: https://qgis.org
- **GitHub 组织**: https://github.com/qgis
- **下载**: https://www.qgis.org/en/site/forusers/download.html
- **文档中心**: https://docs.qgis.org/
- **插件库**: https://plugins.qgis.org/
- **样式中心**: https://plugins.qgis.org/styles/

### 生态项目
| 项目 | 链接 |
|------|------|
| **QField** | https://github.com/opengisch/QField |
| **QFieldCloud** | https://github.com/opengisch/QFieldCloud |
| **qwc2** | https://github.com/qgis/qwc2 |
| **qgis2web** | https://github.com/qgis2web/qgis2web |
| **Qgis2threejs** | https://github.com/minorua/Qgis2threejs |
| **qgis_mcp** | https://github.com/jjsantos01/qgis_mcp |
| **Google Earth Engine 插件** | https://github.com/gee-community/qgis-earthengine-plugin |
| **TimeManager** | https://github.com/anitagraser/TimeManager |

### 社区资源
- **邮件列表**: https://lists.osgeo.org/mailman/listinfo/qgis-user
- **IRC/Matrix**: #qgis on irc.libera.chat / #qgis:osgeo.org
- **GIS StackExchange**: https://gis.stackexchange.com/
- **Reddit**: https://www.reddit.com/r/QGIS/
- **Flickr 地图展示**: https://www.flickr.com/groups/2244553@N22/pool/

---

## 📈 发展趋势

### 地理空间行业趋势
1. **云原生 GIS**: 云端数据处理和分析
2. **实时 GIS**: IoT 传感器数据集成
3. **AI/ML 集成**: 机器学习和深度学习用于空间分析
4. **3D 可视化**: 城市信息模型 (CIM) 和数字孪生
5. **开放数据**: OpenStreetMap 等开放数据源普及

### QGIS 发展方向
- **性能优化**: 持续改进渲染和处理速度
- **云集成**: QGIS Server 和 QFieldCloud
- **AI 集成**: MCP 等 LLM 集成项目
- **3D 增强**: 3D 地图视图和可视化
- **移动优先**: QField 移动端优化

---

**调研完成时间**: 2026-03-31 18:27 PDT  
**调研工具**: GitHub API, gh CLI, curl, web_fetch
