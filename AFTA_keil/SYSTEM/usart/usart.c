#include <stm32f10x.h>
#include "usart.h"
#include "misc.h"

//串口1接收数组
uint8_t USART_RX_BUF[USART1_RxData_length];
uint8_t Rx_num = 0;
uint8_t USART1_Rx_OK = RESET;

//中断模式帧接收变量
volatile uint8_t USART1_Rx_Frame[8] = {0};
volatile uint8_t USART1_Frame_Index = 0;
volatile uint8_t USART1_Frame_Ready = 0;

/**************************************************************
*功  能：串口1初始化
*参  数：baudrate  波特率
*返回值：无
**************************************************************/
void USART1_Configure(uint32_t baudrate)
{
    GPIO_InitTypeDef GPIO_TypeDefStructure;
    USART_InitTypeDef USART_TypeDefStructure;
    NVIC_InitTypeDef NVIC_TypeDefStructure;

    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOA|RCC_APB2Periph_USART1,ENABLE);

    //TX  复用推挽输出
    GPIO_TypeDefStructure.GPIO_Pin = GPIO_Pin_9;
    GPIO_TypeDefStructure.GPIO_Mode = GPIO_Mode_AF_PP;
    GPIO_TypeDefStructure.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(GPIOA,&GPIO_TypeDefStructure);
    //RX 浮空输入
    GPIO_TypeDefStructure.GPIO_Pin = GPIO_Pin_10;
    GPIO_TypeDefStructure.GPIO_Mode = GPIO_Mode_IN_FLOATING;
    GPIO_Init(GPIOA,&GPIO_TypeDefStructure);

    USART_TypeDefStructure.USART_BaudRate = baudrate;
    USART_TypeDefStructure.USART_Mode = USART_Mode_Rx|USART_Mode_Tx;
    USART_TypeDefStructure.USART_HardwareFlowControl = USART_HardwareFlowControl_None;
    USART_TypeDefStructure.USART_Parity = USART_Parity_No;
    USART_TypeDefStructure.USART_StopBits = USART_StopBits_1;
    USART_TypeDefStructure.USART_WordLength = USART_WordLength_8b;
    USART_Init(USART1,&USART_TypeDefStructure);

#if USART1_ITRX_ENABLE
    //中断优先级配置
    NVIC_TypeDefStructure.NVIC_IRQChannel = USART1_IRQn;
    NVIC_TypeDefStructure.NVIC_IRQChannelPreemptionPriority = 0;
    NVIC_TypeDefStructure.NVIC_IRQChannelSubPriority = 0;
    NVIC_TypeDefStructure.NVIC_IRQChannelCmd = ENABLE;
    NVIC_Init(&NVIC_TypeDefStructure);
    //开启串口1接收中断
    USART_ITConfig(USART1,USART_IT_RXNE,ENABLE);
#endif

    USART_Cmd(USART1,ENABLE);
}

/**************************************************************
*功  能：串口查询模式
*参  数：无
*返回值：无
**************************************************************/
void USART1_Rx_Handler(void)
{
    uint8_t Res;
    if(USART_GetFlagStatus(USART1, USART_FLAG_RXNE) != RESET)
    {
        Res =USART_ReceiveData(USART1);
        USART_SendData(USART1, Res);
        while(USART_GetFlagStatus(USART1,USART_FLAG_TC)!=SET);
    }
}

/**************************************************************
*功  能：串口中断服务函数
*参  数：无
*返回值：无
**************************************************************/
uint16_t USART_RX_STA=0;
void USART1_IRQHandler(void)
{
    uint8_t Res;
    if(USART_GetITStatus(USART1, USART_IT_RXNE) != RESET)
    {
        Res = USART_ReceiveData(USART1);

#if USART1_ITRX_ENABLE
        //中断帧接收模式：累计到帧缓冲区
        if(USART1_Frame_Index < 8)
        {
            USART1_Rx_Frame[USART1_Frame_Index++] = Res;
        }
        if(USART1_Frame_Index == 8)
        {
            USART1_Frame_Ready = 1;
        }
#else
        //原回声模式
        USART_SendData(USART1, Res);
        while(USART_GetFlagStatus(USART1,USART_FLAG_TC)!=SET);
#endif
    }
}

/**************************************************************
*功  能：串口1以字节为单位发送
*参  数：data 发送的字节
*返回值：无
**************************************************************/
void USART1_Send_Byte(uint8_t data)
{
    USART_SendData(USART1,data);
    while(USART_GetFlagStatus(USART1,USART_FLAG_TXE) == RESET);
}

/**************************************************************
*功  能：串口1指定长度发送数据
*参  数：str 数据地址指针  length_num 数据长度
*返回值：无
**************************************************************/
void USART1_Send_Data_length(uint8_t *str,uint8_t length_num)
{
    uint8_t Tx_num = 0;
    do
    {
        USART1_Send_Byte(*(str+Tx_num));
        Tx_num++;
    }
    while(Tx_num < length_num);
}

/**************************************************************
*功  能：串口1发送字符串
*参  数：str 数据地址指针
*返回值：无
**************************************************************/
void USART1_Send_String(uint8_t *str)
{
    uint8_t Tx_num = 0;
    do
    {
        USART1_Send_Byte(*(str+Tx_num));
        Tx_num++;
    }
    while(*(str+Tx_num) != '\0');
}
