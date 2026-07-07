#ifndef __USART_H_
#define __USART_H_
#include <stm32f10x.h>

#define USART1_ITRX_ENABLE 1            //接收中断是否开启
#define USART1_RxData_length  255       //串口1接收数据长度

//中断模式帧接收（8字节定长帧，帧头0x55 帧尾0xBB）
extern volatile uint8_t  USART1_Rx_Frame[8];   //帧缓冲区
extern volatile uint8_t  USART1_Frame_Index;    //帧内偏移
extern volatile uint8_t  USART1_Frame_Ready;    //帧接收完成标志

extern u8  USART_RX_BUF[USART1_RxData_length]; //接收缓冲
extern u16 USART_RX_STA;                       //接收状态标记

void USART1_Configure(u32 baudrate);
void USART1_Send_Data_length(uint8_t *str,uint8_t length_num);
void USART1_Send_String(uint8_t *str);
void uart_init(u32 bound);
void USART1_Rx_Handler(void);

#endif
