# AFTA — 人工智能门禁系统

基于 STM32F103 (Cortex-M3) 的智能门禁系统，滇池学院人工智能班小组项目。

## 项目结构

```
AFTA/
├── AFTA_keil/             # Keil MDK 工程
│   ├── HARDWARE/          # 外设驱动 (MLX90614, HC-SR04, OLED, 舵机, WS2812)
│   ├── SYSTEM/            # 系统层
│   ├── USER/              # 主程序 (main.c + 防拆报警 PB0/PB1)
│   └── article-workspace/ # 技术文章
├── pc_app/                # PC 上位机 (Python/tkinter)
│   ├── app_gui.py         # 主界面 + 业务流程
│   ├── mask_detector.py   # 口罩检测
│   ├── serial_protocol.py # 串口协议
│   ├── yolo_detector.py   # 人脸检测/识别
│   ├── face_db.py         # 人员数据库
│   └── record_log.py      # 通行记录
├── doc/                   # 项目文档
├── tools/                 # 工具脚本
└── README.md
```

## 硬件平台

- **MCU**: STM32F103 (ARM Cortex-M3)
- **IDE**: Keil MDK (uVision)
 - **外设**: MLX90614(红外测温), HC-SR04(超声波), OLED, SG90(舵机), WS2812(RGB), 微动开关(防拆), 蜂鸣器
 
 ## 功能特性
 
 - ✅ 超声波触发检测（<10cm 启动摄像头）
 - ✅ 人脸检测 + 身份识别（yuNet ONNX + 三级降级）
 - ✅ MLX90614 非接触体温采集
 - ✅ 口罩检测（ONNX/颜色启发式，可开关）
 - ✅ 门禁逻辑（身份+体温双条件 → 舵机开门 5s 自动关闭）
 - ✅ 防尾随检测（视觉人脸计数，连续 3 帧多人触发）
 - ✅ 分级权限（管理员全天候 / 普通用户限时段）
 - ✅ 通行记录 CSV 持久化（1000 条）
 - ✅ 远程开门（GUI 按钮 → 串口控制 STM32）
 - ✅ 防拆报警（NC 微动开关触发 → WS2812 闪烁 + 蜂鸣器 + PC 弹窗）

## 快速开始

1. 打开 `AFTA_keil/USER/Test.uvprojx`
2. 配置好编译器与 Debug 工具链
3. 编译并下载到目标板

## 许可证

本项目仅供学习参考。
