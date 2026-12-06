# Hunter130S 机器人仿真展示

Ubuntu 24.04 上的 MuJoCo 桌面应用。它读取 `hunter_deploy` 的 Hunter130S 29 关节 MJCF、网格、AMP 行走策略和 GenCoord SuperMimic 舞蹈策略。两套策略均以 50 Hz 驱动同一个自由基座机器人。

## 在 Ubuntu 24.04 上安装

克隆仓库并在桌面终端安装依赖。

```bash
git clone https://github.com/JustForFun2049/hunter130s_sim.git
cd hunter130s_sim
sudo apt update
sudo apt install python3-venv libgl1 libegl1 libxcb-cursor0 libxkbcommon-x11-0 fonts-noto-cjk
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
./run.sh
```

机器人模型与策略默认从 `assets/hunter_deploy` 读取，它们来自部署仓库的 `2d4a85f09f8f` 版本。如需换用另一份部署仓库，可覆盖路径。

```bash
./run.sh --deploy /path/to/hunter_deploy
```

### 使用便携包

持有便携包时，可将 `Hunter130S-Ubuntu24.04-amd64.tar.gz` 复制到 Ubuntu 24.04（x86_64）桌面电脑，在终端解压并启动。

```bash
tar -xzf Hunter130S-Ubuntu24.04-amd64.tar.gz
cd hunter130s_sim
./run.sh
```

便携包自带 MuJoCo、Qt、ONNX Runtime、中文字体和 Hunter130S 仿真资源，使用目标电脑的系统 Python 3.12 和桌面的 OpenGL 驱动，可离线启动。

## 操作

| 操作 | 控制方式 |
| --- | --- |
| 前进、后退、左右横移 | `W`、`S`、`A`、`D` 或方向键。也可按住右侧对应按钮 |
| 向左或向右转弯 | `Q` 或 `E`，机器人通过迈步转弯 |
| 旋转或平移视角 | 按住左键旋转，按住中键平移 |
| 拉拽施力 | 实时运行时，用右键按住机器人的躯干或四肢并拖动。松开右键卸力 |
| 缩放 | 鼠标滚轮 |
| 跳舞 | 滚动舞蹈列表，选中动作后点「播放舞蹈」。用 `Esc` 或「结束舞蹈」提前回到站姿 |
| 实时动捕 | 切到「Rebocap 动捕」，接收 VMC 骨骼数据后校准并开始跟随 |
| 暂停或继续 | `Space` |
| 重置场景 | `R`，回到起点和初始视角 |
| 切换全屏 | `F11` |

相机默认跟随机器人。中键平移后可点「跟随相机」恢复跟随，或点「复位视角」恢复初始构图。

舞蹈菜单共有 14 段动作，包括「闪身步」「迪斯科」「Single Ladies」「Lush Life」「曳步舞」「莎莎舞」和「爵士步」。公开的 G1 轨迹经重定向后由 Hunter130S 按原速播放。每段动作前后各有约 2 秒的姿态过渡，结束后恢复键盘移动控制。[动作来源和署名](assets/dances/SOURCES.md)

## Rebocap 15 点实时动捕

1. 在 Rebocap 客户端连接设备并完成动作校准，然后打开 PC 面板的「VMC输出」。 [Rebocap VMC 说明](https://doc.rebocap.com/zh-Hans/docs/third_party_software_access/VMC/)
2. 将 VMC 输出端口设为 `39539`，或在两边填写同一个 UDP 端口。同一台电脑使用 `127.0.0.1`。两台电脑使用仿真电脑的局域网 IPv4 地址，并在仿真中勾选「接收局域网数据」。
3. 在仿真中切换到「Rebocap 动捕」，点击「开始接收」。显示「已收到骨骼数据」后，点击「校准并开始跟随」。在 3 秒倒计时内自然站直、面向前方，双手放在身侧。显示「正在缓冲动捕数据」后就可以开始动作。

倒计时结束时，仿真记录人体的自然站姿和机器人在 MuJoCo 中的实际站姿。实时动作以这两个姿态为零位，机器人延迟约 1 秒跟随。SuperMimic 的 0～0.9 秒参考窗口从已收到的动捕数据重定向并插值得到。缓冲不足时，跟随进度等待数据补齐。暂停后继续时会重新缓冲。停止跟随或信号中断时，机器人以校准时记录的站姿为回站目标。

如需使用 Hunter130S 的骨骼尺寸，在 Rebocap 的「骨架设置」中找到「骨架导入」，选择 `Hunter130S.rebo_skeleton` 并开启「应用导入骨架」。文件由 Hunter130S 的 MuJoCo 模型生成，包含每只脚的六个接触点。切换骨架后，在仿真中重新做站姿校准。 [Hunter130S 骨架配置](assets/rebocap/Hunter130S.rebo_skeleton) · [Rebocap 骨架导入说明](https://doc.rebocap.com/zh-Hans/docs/ui_help_doc/control/skeleton_setting/#骨架导入)

动捕模式跟随骨盆朝向以及躯干、手臂、手腕和双腿的姿态。仿真还会用 VMC 骨骼位置重建手相对身体的位置。检测到双手靠近，或手靠近胸口、髋部、另一侧前臂或同侧大腿时，会根据 Hunter130S 的碰撞表面调整手臂目标。接触由骨骼数据推断，精度取决于动作校准、人体比例和机器人关节限位。

SuperMimic 维持平衡，接触力和鼠标拖拽由 MuJoCo 计算。头部随躯干一起移动，地面位移取决于机器人迈步和接触。点击「停止跟随」或按 `Esc` 可回到站姿。信号中断后，重新收到骨骼数据时可再次校准并开始跟随。切回「键盘与舞蹈」即可恢复原来的控制方式。

## 抗外力演示

让机器人站稳，再用右键拖动躯干。橙色箭头显示力的方向，窗口底栏显示实时外力和本次拉拽的峰值，单位是牛顿。拉拽提供水平外力，上限为 110 N，控制器在受力时继续运行。松手后可观察机器人调整姿态。受力过大导致失稳时，软件会复位站姿并显示「失稳后已复位」。[MuJoCo 外力接口](https://mujoco.readthedocs.io/en/3.6.0/programming/simulation.html)
