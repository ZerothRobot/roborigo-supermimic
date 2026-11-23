# SuperMimic 部署适配设计

## 目标

将训练完成的 SuperMimic RoboRigo 21 自由度策略接入 `roborigo-deploy`，由 08「运行与监视」选择任务配置、同步源码与独立资产、构建板端程序并运行离线检查。主机端 `roborigo-deploy/main` 是唯一源码基准；板端只接收提交版本和部署附件。

## 策略契约

- `obs_hist`：`[1, 10, 75]`，包含 10 帧本体观测历史。
- `goal`：`[1, 570]`，包含未来 10 帧参考目标，每帧 57 维。
- `actions`：`[1, 21]`。
- 控制周期为 5 ms，策略频率为 50 Hz。

本体观测包括默认关节位置偏差、关节速度、机体坐标系角速度、投影重力、上一步动作及参考根姿态相对旋转。参考目标包含根位置差、根姿态 6D、局部线速度、局部角速度、关节位置和关节速度。

## 资产流程

1. 从 `logs/roborigo_main/ckpt_*.pt` 导出固定 batch 的 `supermimic_policy.onnx`，保留模型契约和 checkpoint 元数据。
2. 从选定的重定向 CSV 导出 50 Hz 参考动作二进制。
3. 用 PyTorch 与 ONNX Runtime 对照固定输入，最大误差要求不超过 `1e-5`。
4. `tasks/supermimic_roborigo/task.yaml` 声明策略资产及多个动作参考资产的路径、SHA-256、字节数、帧数和片段名。模型与参考数据作为独立附件保存在部署工作区，不提交到 Git。
5. 08 从干净的主机端 `main` 创建 Git bundle；根据提交中的任务清单打包全部附件。板端在部署锁下逐项验证附件并原子安装，记录源码提交号与附件 SHA-256。
6. 数字孪生按清单提供多片段选择和只读预览；选中的片段与运行配置绑定，启动时再次核对部署清单和附件哈希。

## 多片段导出与预览

导出工具支持一次指定多个片段并生成独立的 50 Hz 参考二进制，例如 `python tools/export_reference_bin.py --motion-dir data/lafan1_roborigo --clip walk1_subject1 run1_subject2 dance1_subject1 --output /tmp/references`。任务清单通过稳定片段键引用附件，预览按帧显示 21 轴位置；该显示只用于动作语义核对，不改变策略训练结果或机器人控制状态。部署面板可多选已校验片段并按顺序预览，同时单独指定运行片段。

## 运行入场

SuperMimic 使用 `control.entry_joint_gate_deg = 5` 和 `guard.feedback_max_age_ms = 8`。按下策略启动后，控制程序比较最新 21 轴关节反馈与参考第 0 帧，并要求反馈年龄不超过配置门限。偏差超限、反馈异常或过期时，拒绝启动并保持在 M 外部保持阶段，不调用策略推理，也不自动改变关节位置。

目前样本参考首帧与 M 姿态的最大关节偏差约为 `0.60 rad`，高于 5° 门限。因此，从 M 姿态直接启动会被拒绝；策略运行前仍需完成经单独评审的安全对齐流程。该限制不通过放宽门限绕过。

## 分支与合并

导出工具、部署适配、08 附件工作流及运行门控在 `feat/supermimic-deployment` 开发。主机端 `main` 保持唯一部署源码基准；功能合入 `main` 并完成离线回归、主机编译和板端无电机自检后，才可由 08 同步到板端。本设计不在板端建立源码提交或直接执行 `git pull`。

## 已实现验收

- ONNX 与 PyTorch 固定输入最大误差为 `3.76e-6`。
- SuperMimic 单帧推理及姿态门控离线自检通过，输出 `device_calls=0`。
- `speech_ft3` 499 帧离线回归继续通过，误差为 `1.19e-6`。
- 08 已可选择任务资产附件；同步包验证任务声明、路径、大小与 SHA-256，并保留失败回滚。
- 08 板端构建清单记录 `roborigo_operator`、`live_selftest` 和 `supermimic_selftest` 三个产物。
