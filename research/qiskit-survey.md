# Qiskit 项目调研报告

**调研时间**: 2026-03-31  
**官方仓库**: https://github.com/Qiskit/qiskit  
**版本**: 活跃开发中 (2026-03-31 最新提交)

---

## 📌 核心发现

**Qiskit** 是 IBM 开源的**量子计算软件开发套件 (SDK)**，全球最流行和性能最优的量子计算软件栈。支持在量子计算机级别进行量子电路、运算符和原语操作。

### 项目概况

| 指标 | 数据 |
|------|------|
| **Stars** | 7,192 ⭐ |
| **Forks** | 2,820 |
| **语言** | Python (核心) + Rust + C++ |
| **创建** | 2017-03-03 (近 9 年历史) |
| **License** | Apache License 2.0 |
| **官网** | https://www.ibm.com/quantum/qiskit |
| **下载量** | 1300 万 + |
| **依赖项目** | 7,000+ |

**核心定位**:
> "Qiskit is the world's most popular and performant software stack for quantum computing and algorithms research."

---

## 🎯 核心优势

### 性能指标
| 指标 | 数据 | 来源 |
|------|------|------|
| **开发者偏好** | 69% 开发者首选 Qiskit | Unitary Foundation 2025 调查 |
| **转译速度** | 83x 更快 | Benchpress 基准测试 |
| **电路优化** | 2-qubit 门减少 29% | Benchpress 基准测试 |
| **生态系统** | 7,000+ 依赖项目 | GitHub 数据 |

### 为什么选择 Qiskit
- **最全面的开源工具套件**: 覆盖量子计算全栈
- **后端无关**: 支持多量子硬件提供商
- **高性能**: 世界最快的转译器 (transpiler)
- **活跃社区**: 全球量子计算研究者和开发者

---

## 🏗️ Qiskit 生态系统

### 核心组件

```
Qiskit 生态系统
├── qiskit (核心 SDK) ⭐7,192
├── qiskit-aer (高性能模拟器) ⭐646
├── qiskit-machine-learning (量子机器学习) ⭐955
├── qiskit-nature (自然科学问题) ⭐375
├── qiskit-finance (量子金融) ⭐314
├── qiskit-optimization (量子优化) ⭐279
├── qiskit-metal (量子硬件设计) ⭐385
├── qiskit-serverless (量子 - 经典混合编排) ⭐110
├── qiskit-tutorials (教程集合) ⭐2,515
└── qiskit-textbook (量子计算教材) ⭐1,018 (已归档)
```

### 组件详情

| 组件 | Stars | 语言 | 描述 |
|------|-------|------|------|
| **qiskit** | 7,192 | Python | 核心 SDK，量子电路/运算符/原语 |
| **qiskit-aer** | 646 | C++ | 高性能量子电路模拟器 (含噪声模型) |
| **qiskit-machine-learning** | 955 | Python | 量子机器学习任务库 |
| **qiskit-nature** | 375 | Python | 量子力学自然科学问题求解框架 |
| **qiskit-finance** | 314 | Python | 量子金融应用 |
| **qiskit-optimization** | 279 | Python | 量子优化算法 |
| **qiskit-metal** | 385 | Python | 超导量子器件设计工具 |
| **qiskit-serverless** | 110 | Python | 量子 - 经典混合资源编排 |

---

## 🔑 核心功能

### 1. 量子信息科学工具包

**功能特性**:
- 从量子门构建量子电路
- 为执行编译电路
- 使用原语 (primitives) 构建和执行实验
- 可视化电路和分析结果

**性能优势**:
- 转译速度比竞争对手快 83 倍
- 生成的电路 2-qubit 门减少 29%

**使用示例**:
```python
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator

# 创建量子电路
qc = QuantumCircuit(2, 2)
qc.h(0)  # Hadamard 门
qc.cx(0, 1)  # CNOT 门
qc.measure_all()

# 转译和优化
simulator = AerSimulator()
transpiled = transpile(qc, simulator)

# 执行
result = simulator.run(transpiled).result()
counts = result.get_counts()
print(counts)
```

---

### 2. 异构编排工具

**Qiskit 插件系统** 连接量子计算资源到现有 HPC 工作负载管理器。

#### 量子硬件插件
- **后端无关**: 支持多量子硬件提供商
- **IBM Quantum**: 原生支持 IBM 量子设备
- **第三方**: 支持 IonQ、Rigetti、Quantinuum 等

#### 量子资源管理
- **QRMI (Quantum Resource Management Interface)**: 标准化量子资源控制
- **Slurm 插件**: 使用 Slurm 工作负载管理器管理量子资源
- **链接**: https://github.com/qiskit-community/spank-plugins

#### Qiskit Serverless
- **功能**: 跨量子 - 经典资源的简单接口
- **场景**: 多云和超级计算用例
- **链接**: https://github.com/Qiskit/qiskit-serverless

---

### 3. 算法开发工具

**Qiskit Addons** - 模块化算法构建块:
- 组合式算法设计
- 支持大规模算法发现
- 灵活的工作流集成

**Qiskit Function Templates** - 预构建代码模板:
- 组合优化问题 (量子近似优化算法 QAOA)
- 物理和化学系统模拟
- 量子核机器学习
- 非线性动力系统模拟 (如流体动力学)

**应用领域**:
| 领域 | 应用 |
|------|------|
| **组合优化** | 旅行商问题、图着色、调度优化 |
| **量子化学** | 分子基态能量计算、反应路径模拟 |
| **量子机器学习** | 量子核方法、变分量子分类器 |
| **物理模拟** | 量子多体系统、凝聚态物理 |

---

### 4. 学习和教育资源

#### 官方教程
- **qiskit-tutorials** ⭐2,515: Jupyter Notebook 教程集合
- **qiskit-community-tutorials** ⭐837: 社区开发的教程
- **qiskit-textbook** ⭐1,018: 量子算法/计算课程补充教材 (已归档)

#### 学习路径
1. **基础**: 量子计算基础 + Qiskit 使用
2. **进阶**: 量子算法设计与实现
3. **专业**: 特定领域应用 (化学、金融、优化)

#### 在线资源
- **IBM Quantum Learning**: https://quantum.cloud.ibm.com/learning
- **Qiskit YouTube**: https://www.youtube.com/@qiskit
- **Slack 社区**: 全球 Qiskit 用户和专家交流

---

## 🚀 快速开始

### 安装
```bash
# 安装核心 Qiskit
pip install qiskit

# 安装模拟器
pip install qiskit-aer

# 安装机器学习模块
pip install qiskit-machine-learning

# 安装自然科模块
pip install qiskit-nature

# 安装金融模块
pip install qiskit-finance

# 安装优化模块
pip install qiskit-optimization

# 或一次性安装全部
pip install qiskit qiskit-aer qiskit-machine-learning qiskit-nature qiskit-finance qiskit-optimization
```

### 第一个量子电路
```python
from qiskit import QuantumCircuit, transpile
from qiskit_aer import AerSimulator
from qiskit.visualization import plot_histogram

# 1. 创建量子电路 (2 量子比特)
qc = QuantumCircuit(2, 2)
qc.h(0)  # 在量子比特 0 上应用 Hadamard 门
qc.cx(0, 1)  # CNOT 门，创建纠缠态
qc.measure_all()

# 2. 可视化电路
print(qc.draw())

# 3. 使用模拟器执行
simulator = AerSimulator()
transpiled = transpile(qc, simulator)
result = simulator.run(transpiled, shots=1000).result()
counts = result.get_counts()

# 4. 可视化结果
print(f"结果：{counts}")
plot_histogram(counts)
```

### 访问真实量子计算机
```python
from qiskit_ibm_runtime import QiskitRuntimeService

# 登录 IBM Quantum
service = QiskitRuntimeService(channel="ibm_quantum", token="YOUR_API_TOKEN")

# 选择后端
backend = service.least_busy(operational=True, simulator=False)
print(f"使用设备：{backend.name}")

# 提交任务
from qiskit import transpile
job = service.run(program_id="sampler", inputs={"circuits": qc})
result = job.result()
```

---

## 🌟 社区与生态系统

### 社区资源
| 资源 | 链接 |
|------|------|
| **Slack 社区** | https://airtable.com/appkU8W0NtENifBxX/shrv2nz4kGxpCAsOp |
| **GitHub 组织** | https://github.com/Qiskit |
| **社区项目** | https://github.com/qiskit-community |
| **YouTube** | https://www.youtube.com/@qiskit |
| **活动** | https://www.ibm.com/quantum/events |

### 扩展项目
社区成员创建的扩展资源可在 Qiskit 生态系统中找到:
- **PennyLane-Qiskit**: https://github.com/PennyLaneAI/pennylane-qiskit (⭐集成)
- **Spank 插件**: https://github.com/qiskit-community/spank-plugins (资源管理)
- **Benchpress**: https://github.com/Qiskit/benchpress (性能基准测试)

---

## 📊 项目对比

### Qiskit vs 其他量子计算框架

| 框架 | 开发商 | Stars | 语言 | 特点 |
|------|--------|-------|------|------|
| **Qiskit** | IBM | 7,192 | Python | 最流行，完整生态，IBM 硬件集成 |
| **PennyLane** | Xanadu | 3,127 | Python | 量子机器学习专长，硬件无关 |
| **Cirq** | Google | ~3,000 | Python | Google Sycamore 优化 |
| **Forest** | Rigetti | ~1,000 | Python | Rigetti 硬件集成 |

### Qiskit 内部组件对比

| 组件 | 应用场景 | 成熟度 |
|------|----------|--------|
| **qiskit (核心)** | 通用量子编程 | ⭐⭐⭐⭐⭐ |
| **qiskit-aer** | 电路模拟与测试 | ⭐⭐⭐⭐⭐ |
| **qiskit-machine-learning** | 量子 ML 研究 | ⭐⭐⭐⭐ |
| **qiskit-nature** | 量子化学/物理 | ⭐⭐⭐⭐ |
| **qiskit-finance** | 量子金融应用 | ⭐⭐⭐ |
| **qiskit-optimization** | 组合优化问题 | ⭐⭐⭐⭐ |
| **qiskit-metal** | 量子硬件设计 | ⭐⭐⭐ |

---

## 💡 关键洞察

### 1. Qiskit 的设计哲学
```text
→ 开源优先 (Apache 2.0)
→ 后端无关 (支持多硬件提供商)
→ 性能驱动 (83x 转译速度优势)
→ 社区驱动 (7,000+ 依赖项目)
→ 教育并重 (完善教程和教材)
```

### 2. 量子计算软件栈层次
```
┌─────────────────────────────────────┐
│     应用层 (Finance, Nature, ML)    │
├─────────────────────────────────────┤
│     算法层 (Addons, Functions)      │
├─────────────────────────────────────┤
│     电路层 (QuantumCircuit)         │
├─────────────────────────────────────┤
│     原语层 (Sampler, Estimator)     │
├─────────────────────────────────────┤
│     硬件层 (IBM, IonQ, Rigetti)     │
└─────────────────────────────────────┘
```

### 3. 与 AI/Agent 框架的关联
虽然 Qiskit 是量子计算框架，但与 AI Agent 系统有潜在结合点:
- **量子机器学习**: Qiskit ML 可用于训练量子神经网络
- **混合工作流**: Qiskit Serverless 编排量子 - 经典混合任务
- **优化问题**: Qiskit Optimization 可用于 Agent 任务调度优化

---

## 🎯 与用户项目的关联

### 你的三个数据分析工具

虽然 Qiskit 是量子计算框架，但以下方面可能相关:

| 工具 | 潜在关联点 |
|------|------------|
| **智能分析报告工具** | 量子优化算法可用于报告生成路径优化 |
| **Small Agent 工具** | 量子机器学习可能加速某些 Agent 训练任务 |
| **Open Manuals 工具** | Qiskit 的教程体系值得借鉴 (Jupyter Notebook + 交互式学习) |

### 技术借鉴
1. **模块化架构**: Qiskit 的插件系统 (addons/functions) 可参考
2. **性能基准**: Benchpress 工具可借鉴用于 OpenClaw 性能测试
3. **教程体系**: Jupyter Notebook 交互式教程模式
4. **社区运营**: Slack + GitHub + YouTube 多渠道社区建设

### 未来探索方向
- **量子启发算法**: 某些量子优化算法可经典模拟，用于数据分析
- **混合工作流**: 经典数据分析 + 量子优化的混合架构
- **教育内容**: 量子计算科普内容创作 (新兴领域)

---

## 📈 发展趋势

### 量子计算行业趋势
1. **实用优势时代**: 从 NISQ (含噪声中等规模量子) 向实用量子优势过渡
2. **混合架构**: 量子 - 经典混合计算成为主流
3. **云访问**: 通过云服务访问量子硬件 (IBM Quantum Experience)
4. **行业应用**: 金融、制药、材料科学等领域探索

### Qiskit 发展方向
- **性能优化**: 持续改进转译速度和电路优化
- **生态系统扩展**: 更多领域特定模块 (Nature, Finance, Optimization)
- **教育普及**: 降低量子编程门槛
- **工业合作**: 与企业共建量子应用案例

---

## 🔗 资源汇总

### 官方资源
- **官网**: https://www.ibm.com/quantum/qiskit
- **GitHub**: https://github.com/Qiskit/qiskit
- **文档**: https://docs.quantum.ibm.com/
- **学习平台**: https://quantum.cloud.ibm.com/learning
- **YouTube**: https://www.youtube.com/@qiskit

### 核心仓库
| 仓库 | 链接 |
|------|------|
| **qiskit** | https://github.com/Qiskit/qiskit |
| **qiskit-aer** | https://github.com/Qiskit/qiskit-aer |
| **qiskit-tutorials** | https://github.com/Qiskit/qiskit-tutorials |
| **qiskit-machine-learning** | https://github.com/qiskit-community/qiskit-machine-learning |
| **qiskit-nature** | https://github.com/qiskit-community/qiskit-nature |
| **qiskit-finance** | https://github.com/qiskit-community/qiskit-finance |
| **qiskit-optimization** | https://github.com/qiskit-community/qiskit-optimization |
| **qiskit-metal** | https://github.com/qiskit-community/qiskit-metal |
| **qiskit-serverless** | https://github.com/Qiskit/qiskit-serverless |

### 社区资源
- **Slack**: https://airtable.com/appkU8W0NtENifBxX/shrv2nz4kGxpCAsOp
- **Benchpress**: https://github.com/Qiskit/benchpress
- **Spank 插件**: https://github.com/qiskit-community/spank-plugins
- **社区教程**: https://github.com/qiskit-community/qiskit-community-tutorials

---

## 📊 项目数据总览

| 指标 | 数值 |
|------|------|
| **核心仓库 Stars** | 7,192 |
| **生态系统总 Stars** | ~15,000+ |
| **总 Forks** | ~5,000+ |
| **下载量** | 13,000,000+ |
| **依赖项目** | 7,000+ |
| **开发者偏好** | 69% 首选 |
| **转译速度优势** | 83x |
| **电路优化** | 2-qubit 门减少 29% |
| **创建时间** | 2017-03-03 |
| **运营时间** | 近 9 年 |

---

**调研完成时间**: 2026-03-31 18:23 PDT  
**调研工具**: GitHub API, gh CLI, curl, web_fetch
