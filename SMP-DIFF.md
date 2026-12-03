# 副核启动：参考实现 vs 我们（三张表）

参考：`unixnu-core/patches/xnu/native-smp-secondary.patch`（24 行）、`unixnu-core/drivers/ArmCpu/ArmCpu.cpp`、
`uniXNU-core/docs/.vitepress/device-records/{alioth,oneplus13t,sheng}.toml`
我们：`patches/xnu-ipados18/0001-diting-darwin24.patch`、`drivers/ArmCpu/ArmCpu.cpp`、`dts/diting.dts`
构建树：VM `/opt/u/tree/.cache/xnu-work`（真正被编译的那份）

## 一、我们有，且与参考一致（不用动）

| 项 | 我们 | 参考 | 判定 |
|---|---|---|---|
| `MAX_CPUS` | `ARM64_BOARD_CONFIG_DITING` → `MAX_CPUS 8`（`pexpert/pexpert/arm64/board_config.h`） | sheng 把 BCM2837 板从 4 改 8 | 一致（我们是板级 8） |
| MPIDR→核号掩码 | `#if HAS_CLUSTER \|\| defined(GENERIC_PSCI_SMP)` → `and x0,x15,#0xFFFF`（`start.s:199`） | 同（sheng 用 `BCM2837` 触发） | 一致 |
| cpu_data 扫描 | `ldr x21,[x1,CPU_DATA_PADDR]` / `ldr w2,[x21,CPU_PHYS_ID]` / 16B 步长 / `MAX_CPUS*16` 结束 | XNU stock | 一致 |
| handler 校验 | 只认 `resume_idle_cpu` / `start_cpu`，否则 `Lskip_cpu_reset_handler: b .` | XNU stock | 一致 |
| `start_cpu` 的 MMU 建立 | TCR/TTBR0/TTBR1/MAIR/TLBI/VBAR/SCTLR + `Ltrampoline` + `arm_init_tramp` 里 `phystokv` | XNU stock | 一致（forensic26/27 已实测走到 stage 7） |
| kext 发 CPU_ON | `ArmCpu::startCPU`：`psciConduit` → `ml_static_vtop(LowResetVectorBase)` → `cleanToMemory` ×3 → `psci_call(0xc4000003…)` | `unixnu-core/.../ArmCpu.cpp:812` 逐字相同 | 一致 |
| Clutch 单 pset | 已打 `zzzz-…-diting-single-pset.patch`（`sched_clutch.c` 两处 `multiple_psets_enabled FALSE`） | oneplus13t build62/63 同做法 | 一致 |
| IPI 相关 boot args | `armcpu-spi-ipi=1 armcpu-self-ipi=1` 已在 boot args | alioth/sheng 同 | 一致 |

## 二、参考有、我们没有 / 未确认

| 项 | 参考 | 我们 |
|---|---|---|
| `sheng-smp-gic=1`（boot CPU 预先准备新核 redistributor） | alioth/oneplus13t 记录里有 | ArmCpu 内有 `gRemoteGic` 逻辑但**未见对应 boot arg 解析**，未验证是否走到 |
| 设备记录里的 SMP 配方默认值 | sheng: `sheng-smp=1 armcpu-spi-ipi=1` | 我们 ArmCpu 是 fork，无 `sheng-smp` 门槛（`cpus>1` 直接启动副核）——功能等价，但没有参考的开关约束 |
| `unixnu,cluster-type` 与 `native-smp-type-clusters.patch` 成对 | alioth 要求成对，否则 `cluster_phys_to_logical` 越界 | 我们 `MAX_CPU_CLUSTERS 1`，未使用 cluster 逻辑，风险低但未核 |

## 三、我们改歪 / 自造（要清掉或复核）

| 项 | 位置 | 说明 |
|---|---|---|
| EL2→EL1 下沉 shim | 构建树 `start.s`（`Lditing_el1_ready` 段） | forensic31/32 实测证明**无效也不必要**（到 `Ltrampoline` 时 `here-el=0x4`、SCTLR M=1）⇒ 应删除 |
| 探针群 `diting_stage/diting_info/diting_secondary_ping` | `start.s` + `machine_routines.c` | 只作诊断，最终版应移除（保留 `psci:` 与 `ArmCpu:` 日志即可） |
| `GENERIC_PSCI_SMP` 分支的 VBAR 设置 | `start.s:164-172`（`LowSecondaryExceptionVectorBase` + `SCTLR_EL1=0x30D00800`） | 注释写「retain Diting's independent boot-console vectors」，是**我们改过**的 stock 分支；stock 用 `LowExceptionVectorBase`。需与参考机对照确认是否引入差异 |
| `psci_smp.c` 整体 | 我们补丁**新建**该文件（stock 11417 无此文件） | 它由我们/上游移植而来，等价性未与参考机二进制对照；但 `clean` 清单覆盖 `__TEXT/__DATA_CONST/__TEXT_EXEC/__DATA/__BOOTDATA` + 每个 cpu_data，方向正确 |

## 四、当前唯一待证的一点（一张镜像回答）

`start_cpu` 里 `cbz x21,1f` 分支取 `cpu_ttep` 写 TTBR1，**副核读到的 `cpu_ttep = 0`**（forensic30/31/32 的 `DITING INFO ... ttep=0`）。
- 若 boot CPU 侧读到的 `cpu_ttep` 非 0 ⇒ 副核读到的是**未落盘的旧值**（cache 可见性问题）⇒ 补 clean 即解。
- 若两侧都是 0 ⇒ 我们的 pmap 从未写这个全局（diting 的窗口化 pmap 路径）⇒ TTBR1 必须改用 `kernel_pmap->ttep`。

`forensic34`（sha `1817651252fde22b8963bd8de172e3276a4844086f1162325ed44b746394ada4`）在每次 CPU_ON 前打印：

```
psci: cpu N ttbr1 sources: cpu_ttep=0x… kernel_pmap->ttep=0x…
```

一行即定性，不再需要逐层探针。
