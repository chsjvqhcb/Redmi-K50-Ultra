# UniXNU-diting

Redmi K50 至尊版（`diting` / Qualcomm SM8475 / Adreno 730）的 UniXNU 格式 2 设备仓库。目标系统为
**iPadOS 18.7.10（22H374）/ Darwin 24.6.0 / arm64**，系统输入为 iPad7,11 / J171AP。

- 核心构建工具：[UniXNU](https://github.com/UniXNU/UniXNU)
- 固件：仓库内 `platform-firmware/ditingPkg` 的 FDF 内嵌 `sm8475-xiaomi-diting.dtb`；外部 `uefi-diting` 开发树只作参考
- 官方说明：[仓库迁移](https://unixnu.com/zh/porting/migration)、[设备仓库](https://unixnu.com/zh/porting/device-repository)、
  [驱动适配](https://unixnu.com/zh/porting/drivers)、[启动验证顺序](https://unixnu.com/zh/porting/bring-up)、
  [日志抓取](https://unixnu.com/zh/porting/log-capture)
- 本设备：[格式 2 配置](migration/format2/README.zh.md)、[系统迁移](migration/ipados18/README.zh.md)、
  [结构化移植记录](porting.toml)、[AGENTS.md](AGENTS.md)、[当前状态](docs/STATUS.md)、[来源说明](docs/PROVENANCE.md)、[架构](docs/ARCHITECTURE.md)、[镜像清单](docs/IMAGES.md)


## 本仓库重建版的实机状态（2026-12-03）

这一节写的是**本仓库自己重建、自己上机验过**的结果，不是继承来的 Pong 记录。
下方「组件与来源」一节说明哪些历史条目属于 Pong 血统、不能当作 Diting 的证据。

| 已实机观察 | 结果 |
| --- | --- |
| 启动 | 进桌面。走 **`fastboot boot` 临时引导**（`boot-diting-xnu-v4-forensic90.img`，101,195,776 B，sha256 `c6eba5db…`），**从不写 `boot` 分区**；恢复槽保留原厂/TWRP |
| 触控 | 可用。桌面、设置、Safari 均能正常点击与滑动 |
| 亮度 | ✅ **可调**。真因是 ADT `diting-dsi-backlight` 的 `minimum` 为 1，而驱动要求 ≥10；把全部 4 处副本的 `1` 改成 `10` 后滑块生效 |
| Wi‑Fi | ✅ **能连**。首次连接走运营商侧 Captive Portal 放行；连上后 `en0` 正常收发。设置里的密码输入流程仍不完整 |
| 声音 | ❌ **无声，且滑块调不动**。不是音量配置问题：内核里没有功放驱动，见下方说明 |
| 键盘 | ❌ 123 / 符号层切不了；打字时会掉到「手写」输入 |
| 渲染 | ⚠ 浏览器搜索页会闪、会黑（Safari 的多层+缩放合成帧走 CPU 合成回退） |
| App Store | ❌ 能开到登录页，登录报「验证失败，发生未知错误」；本地签名服务一次请求都没收到 |
| 锁屏密码 | 未探查（keybagd / AKS 状态未知） |
| 蓝牙 | 未做。diting 的功放/蓝牙都属新一轮工作 |
| 存储 | 三窗口布局：OS 1 MiB 起 6528 MiB、SystemOS 6529 MiB 起 5120 MiB、Data 11665 MiB 起 8192 MiB，清单在偏移 0。Data 是**新建的 8 GiB 窗口**，不沿用原厂 Data |

### 声音为什么没有：diting 的功放根本没有驱动

当前内核（`8e199945…`，62,959,616 B）里的原文是：

```text
DitingAudio: TFA9873 absent on diting; cs35l41@i2c@880000 pending; stereo output not implemented
DitingAudio2: native stereo output published (cs35l41 amp path pending), no capture
```

即：本移植继承的是 **Pong（Nothing Phone 2）的 TFA9873** 功放代码，而 diting 上没有这颗芯片。
diting 的真实硬件是 **两颗 CS35L41**（live DT 里 `cs35l41@40` / `cs35l41@42`，同在 `i2c@880000`，
reset 脚 gpio 3 / 1，喇叭开关 gpio 52，`wsa883x` 已 disabled）。
所以系统能发布音频设备、能启动 PCM 环，但没有任何功放去放大 ⇒ 永远静音；音量写入的是一个没人消费的增益。
**这不是调参能解决的**，要让 diting 出声需要补三件：`0x880000` 的 QUP I2C 驱动、CS35L41 上电与寄存器初始化、
以及 CS35L41 的 DSP 固件。本机 Android `super.img` 里已定位到 `B-/T-cs35l41-dsp1-spk-prot.bin`、
`…-spk-cali.bin`、`.wmfw` 容器和 `B-/T-music.txt`、`-handfree.txt` 快切配置，但**尚未接入内核**。

### 渲染为什么会闪会黑

`MiniIOMobileFramebuffer::show()` 的 GPU 直通准入是一串 `&&`：**单层 + 无第 1/2/3 层 + 线性 BGRA +
尺寸不缩放 + 源与目标都无偏移 + 宽高等于面板尺寸**。Safari 搜索页是多层且带缩放的合成帧，
必然落到 `diting_scanout_cpu_frame()` 的 CPU 合成路径（Pong 血统实测该路径 20–47 ms/帧），
再叠加 `SWAP_GPU_MS=500` 的保留上一帧、以及空层被填不透明黑 —— 观感就是闪与黑。
主因尚未用日志锁定，`docs/STATUS.md` 记了要取哪三样证据。

仍有键盘数字层、渲染主因、音量与功放、App Store 签名链、锁屏密码、蓝牙问题。
引导参数为 `cpus=8`，**实机测试八核已全部起来、全核可用**。
原生 USB 默认关闭（引导参数 `diting_usb=0`），把参数改成 `diting_usb=1` 即开启，需使用者自行修改；开启后电脑可识别设备、爱思助手能读设备信息，但只能读、不能写入或修改；改为 1 后先看能否正常启动，能正常启动即为正常。

详见 [实机状态与证据](docs/STATUS.md) 和 [构建复现](docs/REPRODUCE-ipados18.md)。

## 组件与来源

`drivers/` 是社区 SM8475 实现（A730 / QCA6490 / SM8475 UFS 等）的 vendored 副本，源自
Chengdong-Yu 的 `pong-*` 仓库（曾以 submodule 引用，现为仓内普通目录，无 `.gitmodules`），本设备复用其板级代码。组件 ID 保持 `DitingPlatform24` 以保留来源、ABI 与验证记录；不要把它标成上游 A740/WCN7850 实现。

**来源纪律**：`porting.toml` 与 `migration/ipados18/` 中的部分记录继承自 Pong（Nothing Phone 2，同 SM8475）真机历史，例如 TFA9873 音频、铃声、121.2–121.6 Hz 刷新率、212.53 GiB Data 与部分 Wi‑Fi/存储结论。它们可以作为实现参照，**不是 Diting 的验证证据**；Diting 的当前结论以本文上节、`AGENTS.md` 的实机条目和 `docs/STATUS.md` 为准。详见 [docs/PROVENANCE.md](docs/PROVENANCE.md)。


## 构建

内核可在 Linux / WSL 使用 `xnu-linux-toolchain` 构建。macOS 用于准备 Apple OS 窗口和原生 APFS 操作。CI 将 [OS 窗口准备](.github/workflows/diting-userdata.yml) 与 [固件和启动镜像](.github/workflows/package.yml) 分开，由手动运行触发。

构建需要与 22H374 匹配的还原输入、板级固件和实机卷布局。OS、SystemOS 和 Data 的 UUID 必须与内核配置匹配。构建、验证命令及镜像和中间文件的保留范围见 [复现文档](docs/REPRODUCE-ipados18.md)。

本仓库**不含**可直接刷写的成品镜像，也不含任何凭据：`local.toml` 只在本地；`local.toml.example`
是模板；开机预置 Wi‑Fi 的 SSID/口令改为编译期宏 `DITING_WIFI_SSID` / `DITING_WIFI_PSK`（默认空 ⇒
不预置，请在设置里手输一次）；`board.toml` 的 `diting_software_keybag` 留 `CHANGEME`，请自行生成一个
随机种子，不需要与他人一致。

## 源码边界

仓库只包含板级源码、补丁、配置和脚本。IPSW、Apple 私有二进制、固件、认证数据、userdata 和构建产物不进入仓库，由脚本在本机获取或生成。原厂 ADSP/固件只保留本地，不提交、不推送。设备级代码采用 BSD-2-Clause-Patent；导入组件保留原始许可证及 SPDX 标记，见 [THIRD_PARTY_NOTICES.md](THIRD_PARTY_NOTICES.md)。

## 免责声明与商标

- 本项目是非官方、独立的硬件适配研究，与 Apple Inc.、小米、高通无隶属、授权或背书关系；相关商标归各自所有者。
- 操作涉及 userdata 分区 LBA 划窗、自建 UEFI 引导与内核替换，可能造成数据丢失或设备无法启动；请先备份，风险由使用者自行承担。
- 仓库不包含、也不分发 Apple 还原镜像、厂商固件或提取后的二进制；这些内容由使用者在自有设备或本地环境获取。
