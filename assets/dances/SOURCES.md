# 舞蹈动作来源

## 闪身步、浪子踢球、狗熊哆嗦毛、摇头晃脑

关节轨迹来自 NJU-R-L-Group-Embodied-Lab 的 SuperMimic-Repro-Sim2Real 项目。使用 `f8f60d7bbdba68468c050ef100af02d752ca238e` 中 `motions/custom_dance/` 的四段 G1 29 关节 CSV。以下链接包含动作说明、来源声明和项目许可证。[公开动作说明](https://github.com/NJU-R-L-Group-Embodied-Lab/SuperMimic-Repro-Sim2Real/blob/main/docs/CUSTOM_MOTIONS.md) · [MIT 许可证](LICENSE-SuperMimic-Repro-Sim2Real)

## G1 Moves

以下动作来自 Mitch Chaiet 和 Experiential Technologies 的 G1 Moves 数据集，表演者为 Jasmine Coro。原始轨迹以 CC BY 4.0 发布。[G1 Moves](https://huggingface.co/datasets/exptech/g1-moves) · [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/)

| 界面名称 | 原始片段 |
| --- | --- |
| 迪斯科 | [J_ShortDance14_Disco](https://huggingface.co/datasets/exptech/g1-moves/blob/5e6a2c25b1730739f339168e29215312503e6dfc/dance/J_ShortDance14_Disco/README.md) |
| Single Ladies | [J_ShortDance13_SingleLadies](https://huggingface.co/datasets/exptech/g1-moves/blob/9ed267dcd6d1938e31eb4068dfead483b76f817c/dance/J_ShortDance13_SingleLadies/retarget/J_ShortDance13_SingleLadies.csv) |
| Lush Life | [J_Dance12_LushLife](https://huggingface.co/datasets/exptech/g1-moves/blob/9ed267dcd6d1938e31eb4068dfead483b76f817c/dance/J_Dance12_LushLife/retarget/J_Dance12_LushLife.csv) |
| Gnarly | [J_Dance11_Gnarly](https://huggingface.co/datasets/exptech/g1-moves/blob/9ed267dcd6d1938e31eb4068dfead483b76f817c/dance/J_Dance11_Gnarly/retarget/J_Dance11_Gnarly.csv) |
| Midnight Sun | [J_Dance23_MidnightSun](https://huggingface.co/datasets/exptech/g1-moves/blob/6491a87341d36665ba09a12fc61ca9b8bce96ae8/dance/J_Dance23_MidnightSun/retarget/J_Dance23_MidnightSun.csv) |
| Woah | [J_Dance3_Woah](https://huggingface.co/datasets/exptech/g1-moves/blob/6491a87341d36665ba09a12fc61ca9b8bce96ae8/dance/J_Dance3_Woah/retarget/J_Dance3_Woah.csv) |
| 曳步舞 | [J_Dance17_Shuffle](https://huggingface.co/datasets/exptech/g1-moves/blob/77896c9d40a9af2e0b90365c725651e9c39778ee/dance/J_Dance17_Shuffle/retarget/J_Dance17_Shuffle.csv) |
| 莎莎舞 | [J_Dance2_Salsa](https://huggingface.co/datasets/exptech/g1-moves/blob/9ed267dcd6d1938e31eb4068dfead483b76f817c/dance/J_Dance2_Salsa/retarget/J_Dance2_Salsa.csv) |
| 爵士步 | [J_ShortDance16_JazzWalk](https://huggingface.co/datasets/exptech/g1-moves/blob/6491a87341d36665ba09a12fc61ca9b8bce96ae8/dance/J_ShortDance16_JazzWalk/retarget/J_ShortDance16_JazzWalk.csv) |
| 西海岸舞步 | [J_Dance8_WestCoast](https://huggingface.co/datasets/exptech/g1-moves/blob/6491a87341d36665ba09a12fc61ca9b8bce96ae8/dance/J_Dance8_WestCoast/retarget/J_Dance8_WestCoast.csv) |

## Hunter130S 适配

使用 G1 的正运动学取得身体和双脚目标，再对 Hunter130S 做逆运动学重定向。G1 Moves 的 60 Hz 轨迹在重定向前统一到 30 Hz。关节角经过轻度平滑，最终参考轨迹以 50 Hz 保存，供 GenCoord SuperMimic 策略跟踪。
