# 开源发布前的清理记录（2026-12-03）

本压缩包是 `UniXNU-diting` 的**源码树副本**，为公开仓库 `Redmi-K50-Ultra` 准备。
下列内容在打包时已被**排除**或**改写**，源码工作目录本身未受影响。

## 一、已排除（不随包发布）

| 排除项 | 原因 |
| --- | --- |
| `refer/`（1.8 GB） | 第三方上游检出（`xnu-11417.140.69`、`linux-7.0.14`、`UniXNU-sheng`、`Ath12kWifi`、`IOStorageFamily-323`、`libdispatch`、`libplatform`、`AvailabilityVersions`）。苹果源码与第三方源码各自有自己的仓库与许可，不在此重发。 |
| `platform-firmware/vendor/`（44 MB） | 上游 Mu/EDK2 的构建工具二进制压缩包。`platform-firmware/seed-ext-deps.py` 里已有 SHA-256 固定值，可重新下载。 |
| `.git/`（704 MB） | 见下方第三节的安全说明 —— **不要把旧的 `.git` 推到公开仓库**。 |
| `build/`、`mac-build/`、`out/` | 本机构建产物与回执。 |
| `*.img`、`*.cdr`、`*.dmg`、`*.ipsw`、`*.aea` | 成品启动镜像与苹果系统/固件包。按既定原则：公开步骤，不公开镜像。 |
| `local.toml` | 本机路径配置（`local.toml.example` 已保留，作为模板）。 |
| `board.toml.prelink-backup-*`、`board.toml.prelink-tool-backup-*` | 本机临时备份，不是树里现行的那份 `board.toml`。 |
| `**/__pycache__/`、`*.pyc` | 字节码缓存，且内含本机构建路径。 |
| `用户数据` | 本树不含任何设备 Data 卷内容、容器、偏好设置或用户文件。 |

苹果官方系统文件（OS / SystemOS / Cryptex / DeviceTree / KernelCache / StaticTrustCache 等）**一个都没有**进入本包；脚本只描述如何从本机 IPSW 现场生成它们。

## 二、已改写（源码内的敏感字面量）

| 位置 | 原内容 | 现内容 |
| --- | --- | --- |
| `userland/wifi-service18.m` | 硬编码的家庭 Wi-Fi SSID 与口令（用于开机预热密码） | 改为编译期宏 `DITING_WIFI_SSID` / `DITING_WIFI_PSK`，默认空 ⇒ 不预热；口令请自行在设置里输入一次 |
| `board.toml`（`[payload] kernel_args`） | `diting_software_keybag=<真实种子十六进制>` | `diting_software_keybag=CHANGEME` |
| `scripts/build-ipados18-prelinked-boot.py` | 同上种子 | 同上 `CHANGEME` |
| `docs/archive/2026-11-10-eacces-brief.md` | 同上种子 | 同上 `CHANGEME` |
| 多处文档/脚本（`scripts/inspect-install-readiness.py`、`migration/ipados18/*`、`docs/archive/*`） | 真实 fastboot 设备序列号、Qualcomm 序列号 | `FASTBOOT_SERIAL` / `QUALCOMM_SERIAL` |

**`diting_software_keybag`**：这是本移植自带软件 keybag（`patches/xnu-ipados18/0001-diting-darwin24.patch` 里的 `diting_software_keybag` 引导参数）的种子值。公开版留 `CHANGEME`；要出可用镜像，自己生成一个随机种子填入即可（不需要与他人相同）。
**`unique_chip_id`** 在 `board.toml` 里本来就是 `"required"`，从未落盘（`scripts/package.sh` 从环境变量 `UNIXNU_UNIQUE_CHIP_ID` 取）。

## 三、保留但请评审注意（不是泄漏，但涉及第三方/身份）

1. **`board.toml:96` `"serial-number" = "CF4V75YGP0D"`** —— 这是本移植**按固定种子生成的合成序列号**（等同于黑苹果的 SMBIOS 形态），不是任何真实苹果设备或他人硬件的序列号，注释里已写明。要公开发布，请确认你接受它作为「iPhone 17,1 伪装身份」的公开默认值。
2. **`/Users/desktop/...`、`/Volumes/PongDev/...`、`/Volumes/Untitled/...`** —— 这些是 **Pong（Nothing Phone 2）上游移植线**记录里的路径，随 `migration/ipados18/` 一起继承下来，不是本机路径；保留是为了不篡改上游记录的出处。
3. **`scripts/diting_paths.py`** 里的 `/Volumes/Untitled/Diting-iPadOS18`、`/Volumes/DitingDev` —— 是**历史默认值**，均有 `DITING_INPUTS` / `DITING_WORK` 环境变量覆盖，CI 上不依赖它们。
4. **`.github/workflows/`** 四个工作流使用的是 GitHub 托管 runner（`macos-15-intel` / `ubuntu-latest`），把 `GITHUB_TOKEN` 用于 GitHub 域名（`scripts/prepare-xnu-source.py`），没有自建 runner、没有内嵌凭据。
5. **`docs/IMAGES.md`** 里是本机镜像的**尺寸与 SHA-256**，不含镜像本身。

## 四、★ 关于旧的 `.git`（重要）

本包**不含** `.git`。原因两条：

1. 旧仓库的 `origin` 指向 `https://gh-proxy.com/https://github.com/gregkh/linux.git`（一个镜像代理地址，与项目无关），不适合带进公开仓库。
2. **`board.toml` 的 `diting_software_keybag` 真实种子已经存在于旧仓库的提交历史里**（`git show HEAD:board.toml` 可查到）。所以：

> **不要把旧的 `.git` 推到公开仓库。** 应当用本包的内容 `git init` 一个全新仓库再提交（提交历史从零开始），否则历史里的种子会随仓库一起公开。
> 如果确实要保留历史，请先用 `git filter-repo` 把 `board.toml` 里的那行清掉，再推。

## 五、包内自检结果（打包时实测）

- 文件数 867，未压缩 11 MB。
- 已确认**不存在**：家庭 Wi-Fi SSID/口令、真实设备序列号、本机用户名路径、内网 IP（`192.168.` / Tailscale 段）、邮箱、SSH 公钥、访问令牌。
- 已确认**不存在**：`local.toml`、`out/`、`refer/`、`build/`、`mac-build/`、`platform-firmware/vendor/`、任何 `*.img`/`*.cdr`/`*.dmg`/`*.ipsw`、任何 `__pycache__`。
