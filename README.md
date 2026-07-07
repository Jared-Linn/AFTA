# AFTA — 人工智能门禁系统

基于 STM32F103 (Cortex-M3) 的智能门禁系统，滇池学院人工智能班小组项目。

## 项目结构

```
AFTA/
├── AFTA_keil/             # Keil MDK 工程
│   ├── CORE/              # Cortex-M3 内核文件
│   ├── FWLIB/             # STM32 标准外设库
│   ├── HARDWARE/          # 外设驱动
│   │   ├── BH1750/        # 光照传感器
│   │   ├── MLX90614/      # 红外温度传感器
│   │   ├── OLED/          # OLED 显示屏
│   │   ├── SteerGear/     # 舵机
│   │   └── WS2812/        # WS2812 LED
│   ├── SYSTEM/            # 系统层（延时、串口、sys）
│   │   ├── delay/
│   │   ├── sys/
│   │   └── usart/
│   ├── USER/              # 主程序入口
│   └── article-workspace/ # 技术文章网页项目
│       └── article/       # Reacticle 文章组件
├── doc/                   # 项目文档
├── tools/                 # 工具脚本
└── README.md
```

## 硬件平台

- **MCU**: STM32F103 (ARM Cortex-M3)
- **IDE**: Keil MDK (uVision)
- **外设**: BH1750, MLX90614, OLED, 舵机, WS2812

## 快速开始

1. 打开 `AFTA_keil/USER/Test.uvprojx`
2. 配置好编译器与 Debug 工具链
3. 编译并下载到目标板

## 许可证

本项目仅供学习参考。
