# Diting 实机状态（2026-12-03 · 本仓库重建版）

当前基线：Redmi K50 至尊版（`diting` / SM8475 / Adreno 730）+ iPadOS 18.7.10（22H374）/ Darwin 24.6.0 / arm64。
系统输入为 iPad7,11 / J171AP 的还原镜像，公开内核源码为 `xnu-11417.140.69`。

**本文件只写本仓库自己重建、自己上机看到的证据。** 继承自 Pong（Nothing Phone 2）的条目
（TFA9873 音频、铃声、121.2–121.6 Hz、212.53 GiB Data 等）不在此列，也不算 Diting 的证据，见
[PROVENANCE.md](PROVENANCE.md)。

## 一、实机结果

| 项目 | 观察 |
| --- | --- |
| 启动方式 | `fastboot reboot bootloader` + `fastboot boot <镜像>` **临时引导**，从不写 `boot` 分区；掉电即回原厂。`boot_a` / 恢复槽保持原状 |
| 引导链 | UniXNU 菜单里出现 `Diting iPadOS 18.7.10` 条目（**菜单第一项是不是它，是判断引导镜像是否完好的第一指标**）→ DarwinBoot → XNU → 桌面。菜单底部常驻红字 `config error: unixnu.toml line 1: expected a key` 属正常现象，不代表引导失败 |
| 桌面 | 进入桌面；触控点击、滑动、设置、Safari 均可用 |
| 显示 / 亮度 | 面板 42_02_0a，1220×2712。**亮度可调**（唯一用「读源码找硬校验 → 对 ADT 实际值 → 一行改」一步命中的项） |
| 渲染 | 浏览器搜索页**会闪、会黑**；主因未用日志锁定，见第四节 |
| Wi‑Fi | **能连**。首次连接需要运营商侧 Captive Portal 放行；连上后 `en0` 正常收发。设置里输密码的流程仍不完整（当前绕过办法是在备忘录里写好口令再粘贴） |
| 声音 | **无声，滑块调不动**。原因见第三节：diting 的功放（双 CS35L41）没有任何驱动 |
| 键盘 | 123 / 符号层切不了；打字会掉到「手写」。四步兼容钩子**全部执行**但无效，见第三节 |
| App Store | 能打开到登录页；登录报「验证失败，发生未知错误」；本地签名服务的请求计数为 **0** |
| 锁屏密码 | 未探查（`keybagd` / AKS 状态未知） |
| 蓝牙 | 未做 |
| 原生 USB | 默认关闭（引导参数 `diting_usb=0`）；改成 `diting_usb=1` 即开启，需使用者自行修改，开启后电脑/爱思助手可读设备信息（只读、不能写），能正常启动即为正常 |
| 八核 | 引导参数为 `cpus=8`；实机测试八核已全部起来、全核可用 |
| 存储 | 三窗口：OS `0x100000` 起 6528 MiB、SystemOS `6529 MiB` 起 5120 MiB、Data `11665 MiB` 起 8192 MiB；SHNGROOT 清单在偏移 0。Data 为新建 8 GiB 窗口 |

## 二、当前盘上的资产（实测，2026-12-03）

- 内核 `kernel.macho`：**62,959,616 B**，sha256
  `8e199945f713bd9d57ebdfeaff4ff537564714cdfd26b08538aaae807a29bece`
- 引导镜像 `boot-diting-xnu-v4-forensic90.img`：**101,195,776 B**，sha256
  `c6eba5dba5e867fc3340b8bafd2775acd82306f3b0e7caad228b9235671c3590`
  - v4 容器布局：header 4096 + kernel 516,879 + 补齐到 4096 的 pad + ramdisk 100,667,392 + signature 4096
  - `PONGFAT1` 卷落在偏移 **524,288**；FAT 长度 100,663,296 B（**这个数字必须和头部声明一致**，
    曾经因为提取作业被 kill 拿到 82,983,566 B 的半截 FAT，结果菜单只剩下 action 项、找不到引导条目）
- OS 窗口：sha256 `8ab05390075f8f57f7da182955bd96a0080e01961c356249189651895d02d41c`
- SHNGROOT 清单 `shngroot22.bin`：sha256
  `b73797fe7b35006212e4a58024f9420d101406f6e76539646cdd6a6e92bfff55`
- 回退：`forensic89` 可用（老内核，512 字节注入缓冲，商店注入不生效但能进桌面、亮度/Wi‑Fi 正常）；
  三窗口 + 引导镜像 + 清单的成套备份在本地保留

### OS 窗口里的文件缺口（这盘 OS 是「clean 基座 + 手工补件」，不是全流程产物）

| 存在 | 缺失 |
| --- | --- |
| `/diting/init`（71,408 B，`configured[4096]`） | `/diting/libditing-audio-codecs18.dylib` |
| `/diting/libditing-ui18.dylib`（195,696 B） | `/diting/audio-route` 及其 LaunchDaemon（`LaunchDaemons` 里只有 `org.unixnu.diting.wifi-service.plist`） |
| `/diting/libditing-mescal.dylib`（69,496 B） | `/diting/firmware/adsp.mbn` |
| `/diting/wifi-service18`（110,480 B） | `/diting/libditing-usb18.dylib` |
| `/diting/audio-hal18/DitingAudio.driver`（107,184 B + Info.plist + 签名） | — |
| `/System/Library/Audio/Plug-Ins/HAL`（9 个 Apple 驱动，供 bindfs 覆盖） | — |

`init` 的音频段（`userland/init.c` 的 `prepare_boot_services()`）要求
`/diting/audio-hal18` 与 `/System/Library/Audio/Plug-Ins/HAL` 同时存在且权限正确，才会把前者
`mount("bindfs", hal, …)` 盖到后者上，把 Apple 的板级 HAL 插件藏起来、只留 DitingAudio。
**它成功和失败都只打一行 `Diting init: Darwin24 board HAL view result=`**，失败时一行都不打
（条件不满足直接跳过）—— 所以「日志里没有这行」不能当成「mount 没执行」。

## 三、三个已定位到机制的问题

### 1. 声音：功放没有驱动（不是音量配置）

内核里的原文：

```text
DitingAudio: TFA9873 absent on diting; cs35l41@i2c@880000 pending; stereo output not implemented
DitingAudio2: native stereo output published (cs35l41 amp path pending), no capture
```

- 继承来的是 **Pong 的 TFA9873**，diting 上没有这颗芯片。
- diting 的 live DT（`platform-firmware/diting-live.dts`）：`cs35l41@40`（右/"B"）与 `cs35l41@42`（"T"），
  同在 `i2c@880000`，`reset-gpios` 为 tlmm gpio **3** / **1**，`spk-sw-gpios` gpio **52**，
  `cirrus,fast-switch` 指向 `B-/T-music.txt`、`B-handfree.txt`、`T-handset.txt`；`wsa883x` 为 disabled。
- 结果：IOAudio2 原生设备能发布、StartIO 能跑、PCM 能进环，但**没有功放放大** ⇒ 永远静音；
  音量写入的是一个没人消费的增益 ⇒ 「满格、调不动、没声」三件事同一个原因。
- 出声需要三件：`0x880000` 的 QUP **I2C** 驱动（现在只有 SPI geni，触摸那条）、CS35L41 上电/reset 与
  寄存器初始化、CS35L41 的 **DSP 固件**。
- 固件来源：本机 Android `super.img` 里已定位到 `B-/T-cs35l41-dsp1-spk-prot.bin`、`…-spk-cali.bin`、
  `WMDR` 容器（`.wmfw`）以及 `B-/T-music.txt`、`-handfree.txt` 快切配置；**尚未提取接入**。
  仓库与 OS 卷都不含这些固件（`proprietary-files.txt` 已写明不存固件）。

### 2. 键盘：钩子全执行、效果为零；而且源码与 dylib 不同源

ramoops 里四条钩子全部打印：

```text
Diting keyboard: InputUI TIKeyboardLayoutFactory native phone layout file selected
Diting keyboard: native phone screen traits selected
Diting keyboard: InputUI native phone idiom selected
Diting keyboard: InputUI phone idiom patch on (diting_kbd_phone=1 product=iPhone17,1)
```

但 123 / 符号层依旧切不了。原因之一是可查的：卷里的 `libditing-ui18.dylib` 含
`native phone layout file selected` 等字符串，而仓库 `userland/ui_compat18.c` 里 **0 次**出现
`keyboard_phone_factories` / `layoutsFileName` —— **那版 dylib 是从已不在仓库里的源码编出来的**，
当前源码无法重建它。要继续调键盘，必须先把源码与 dylib 对齐。
另外「强制读 `KBLayouts_iPhone.dat`」这个方向本身可能有害：我们把 iPad 的 Wildcat 超集复制成了
`KBLayouts_iPhone.dat`，而 phone idiom 下系统请求的布局名可能是 iPhone 原生名。

### 3. App Store：注入配置被截断过一次，现在还有别的门

- 已修：内核 `exec_inject_conf[512]` → `[4096]`。原因是 `init` 拼出来的注入配置实测 **632 B**
  （base 247 + codec 134 + usb 126 + store 125），超过 511 上限 ⇒ store 规则整条丢失。
- 仍未通：改完并上机后，本地签名服务的请求计数**依然是 0**。也就是「512 不是唯一的门」。
- 已确认成立的部分：Mac 侧签名器能用 Apple 自己的 CoreFP 软件引擎（Unicorn 模拟 x86）产出
  **真签名**（32 B → 501 B，HTTP 200）；手机与 Mac 同网段可达；iOS 的 ATS 会拦明文 HTTP，
  因此签名请求已改成 BSD raw socket（不经 NSURLSession）。
- 未验证的三件事（需要一次干净的 ramoops）：① `Diting init: SAP/Mescal signing adapter selected`
  有没有打印；② dylib 被 dyld 加载时有没有报错；③ `appstored` 有没有报 hook 未命中。
  取之前必须**关掉 `diting_exec_diag=1`**（它每次开机打 84 条 syscall 行，把 ramoops 冲满）。

## 四、渲染：现象清楚、主因待证

`MiniIOMobileFramebuffer::show()` 的 GPU scanout 准入条件是一串 `&&`：

```text
单层 && 无第1/2/3层 && 线性 BGRA && 尺寸≥面板 && 无源/目标偏移
     && 源宽高==面板宽高 && 目标宽高==面板宽高
```

Safari 搜索页是**多层 + 带缩放**的合成帧 ⇒ 必然落到 `diting_scanout_cpu_frame()` 的 CPU 合成路径，
逐层 `drawLayer()` 连双线性缩放都在 CPU 上做。再叠加两个已知行为：

- `SWAP_GPU_MS = 500`：GPU 表面 500 ms 未完成就 `return kIOReturnNotReady`（保留上一帧）；
- 四条 surface 全空时把 framebuffer **填成不透明黑**（`zzzzz-diting-wake-scanout-alpha.patch` 末段，
  这条补丁本身是为了消除 CPU/GPU 两条路径切换时的 alpha 跳变）。

⇒ 「闪 = 旧帧/新帧交替」、「黑 = 空层被填黑」都能被这条链解释，但**哪一环是主因尚未用日志确认**。
下一步要取的证据：一次 ramoops（关 `diting_exec_diag=1`、开 `applog=1`，并打开
`native_gpu_trace` 的帧记录），看 `swap` 的层数分布、是否带缩放、`status=3`（kNoResource）
出现频率、以及 `retaining the last completed frame` 的次数。**拿到这三条之前不改准入条件。**

## 五、引导参数（当前基线）

```text
-v keepsyms=1 cpus=8 diting_allow_unauthenticated_root=1 cs_enforcement_disable=1
cs_library_val_enable=0 amfi_get_out_of_my_way=1 -apfs_shared_datavolume debug=0x14e serial=0
diting_disable_swap=1 diting_skip_setup=1 diting_adsp=2 diting_audio=2 diting_ufs_readwrite=1
diting_ufs_stall=0 diting_wifi=1 ignition_level=1 dyld_flags=0x8 launchd_rd=md0
launchd_unsecure_cache=1 diting_init_trace=1 diting_exec_diag=1 applog=1
diting_software_keybag=CHANGEME diting_display=1 diting_software_ui=0 diting_ui_software=0
diting_touch=1 diting_buttons=1 diting_build=ipados18-22H374 diting_gpu_scanout=1
diting_gpu_pool_mib=256 diting_metal_global=1 diting_gpu_lock_max=1 diting_usb=0
diting_usb_mux=1 diting_usb_iphone=1 diting_rootful=1 diting_console_pause=0 diting_ramoops_ufs=1
diting_adreno_start=1 diting_metal=1 gpu-addon=1 diting_adsp-fw=/private/var/ngpu/firmware
```

`diting_software_keybag` 已改为占位符：这是本移植自带软件 keybag 的种子，各人自己生成一个随机值即可，
不需要与他人一致。`diting_exec_diag=1` 与 `applog=1` 是为定位未完成问题而保留的调试开关；
**每修好一个功能就把它对应的开关清掉**，只有还没修好的功能才留着。

## 六、取日志

- ramoops 走 UFS（`diting_ramoops_ufs=1`），落在 iosroot 尾部区域；当前做法是把 `iosroot`
  （`/dev/block/sda38`）尾 8 MiB 整块取回来读。
- 串口 `serial=0`；`diting_console_pause=0` 不暂停控制台。
- 判断引导镜像是否完好，先看 **UniXNU 菜单第一项是不是 `Diting iPadOS 18.7.10`**，
  而不是看底部那行常驻红字。

## 七、复现与接续

- [构建复现和验证步骤](REPRODUCE-ipados18.md)
- [工程记录](../AGENTS.md)（含大量实机观察与已排除的错误方向）
- 实机取证原件（ramoops 转储、镜像哈希、安装回执）只保留在本地，不入库。
