#include "UltrasonicWave.h"
#include "delay.h"
#include "stm32f10x_exti.h"
#include "stm32f10x_tim.h"

unsigned long time_count;
uint8_t display_flag = 0;
char str[100];
uint32_t   status=0;
uint32_t   real_time;
float	dis;

/* TIM3 interrupt: counts 10us intervals for echo timing */
void TIM3_IRQHandler(void)
{
	if(TIM_GetITStatus(TIM3,TIM_IT_Update) == SET)
	{
		status++;
	}
	TIM_ClearITPendingBit(TIM3,TIM_IT_Update);
}

/* Init TIM3 at 1MHz (72MHz/72=1MHz), counts down from 10 => 10us per tick */
void Tran_Timerx_Software_Init(uint16_t arr,uint16_t psc)
{
	TIM_TimeBaseInitTypeDef TIM_TimeBaseTypeDefStructure;
	NVIC_InitTypeDef NVIC_TypeDefStructure;

	RCC_APB1PeriphClockCmd(RCC_APB1Periph_TIM3,ENABLE);

	TIM_TimeBaseTypeDefStructure.TIM_Period = arr;
	TIM_TimeBaseTypeDefStructure.TIM_Prescaler = psc;
	TIM_TimeBaseTypeDefStructure.TIM_CounterMode = TIM_CounterMode_Down;
	TIM_TimeBaseTypeDefStructure.TIM_ClockDivision = TIM_CKD_DIV1;
	TIM_TimeBaseTypeDefStructure.TIM_RepetitionCounter = 0;
	TIM_TimeBaseInit(TIM3,&TIM_TimeBaseTypeDefStructure);

	NVIC_TypeDefStructure.NVIC_IRQChannel = TIM3_IRQn;
	NVIC_TypeDefStructure.NVIC_IRQChannelPreemptionPriority = 1;
	NVIC_TypeDefStructure.NVIC_IRQChannelSubPriority = 3;
	NVIC_TypeDefStructure.NVIC_IRQChannelCmd = ENABLE;
	NVIC_Init(&NVIC_TypeDefStructure);

	TIM_ITConfig(TIM3,TIM_IT_Update,ENABLE);
	TIM_Cmd(TIM3,DISABLE);
}

/* Init PB10(Trig,PP output) and PB11(Echo,IPU input with EXTI11 falling edge) */
void Tran_EXTI_Init(void)
{
	GPIO_InitTypeDef GPIO_TypeStructure;
	EXTI_InitTypeDef EXTI_TypeDefStructure;
	NVIC_InitTypeDef NVIC_TypeDefStructure;

	RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOB | RCC_APB2Periph_AFIO,ENABLE);

	/* PB10 = Trig output */
	GPIO_TypeStructure.GPIO_Pin = GPIO_Pin_10;
	GPIO_TypeStructure.GPIO_Mode = GPIO_Mode_Out_PP;
	GPIO_TypeStructure.GPIO_Speed = GPIO_Speed_50MHz;
	GPIO_Init(GPIOB,&GPIO_TypeStructure);

	/* PB11 = Echo input with pull-up */
	GPIO_TypeStructure.GPIO_Pin = GPIO_Pin_11;
	GPIO_TypeStructure.GPIO_Mode = GPIO_Mode_IPU;
	GPIO_TypeStructure.GPIO_Speed = GPIO_Speed_50MHz;
	GPIO_Init(GPIOB,&GPIO_TypeStructure);

	/* Connect PB11 to EXTI Line 11 */
	GPIO_EXTILineConfig(GPIO_PortSourceGPIOB,GPIO_PinSource11);

	EXTI_TypeDefStructure.EXTI_Line = EXTI_Line11;
	EXTI_TypeDefStructure.EXTI_Mode = EXTI_Mode_Interrupt;
	EXTI_TypeDefStructure.EXTI_Trigger = EXTI_Trigger_Falling;
	EXTI_TypeDefStructure.EXTI_LineCmd = ENABLE;
	EXTI_Init(&EXTI_TypeDefStructure);

	NVIC_TypeDefStructure.NVIC_IRQChannel = EXTI15_10_IRQn;
	NVIC_TypeDefStructure.NVIC_IRQChannelPreemptionPriority = 2;
	NVIC_TypeDefStructure.NVIC_IRQChannelSubPriority = 2;
	NVIC_TypeDefStructure.NVIC_IRQChannelCmd = ENABLE;
	NVIC_Init(&NVIC_TypeDefStructure);
}

/* EXTI11 interrupt: echo falling edge => capture timer & compute distance */
void EXTI15_10_IRQHandler(void)
{
	if(EXTI_GetITStatus(EXTI_Line11) == SET)
	{
		TIM_Cmd(TIM3,DISABLE);
		real_time = status;
		/* S=Vt/2: 10us per tick, 340m/s => 0.34mm/us, *10us=3.4mm/tick, /2=1.7mm/tick */
		/* Subtract 2mm for error compensation, result in mm */
		dis=(float)real_time*1.7-2;
	}
	EXTI_ClearITPendingBit(EXTI_Line11);
}

/* Send 8-cycle 40kHz burst on Trig (PB10) to start ranging */
void Tran(void)
{
	uint8_t i;
	TIM_Cmd(TIM3,ENABLE);
	status = 0;

	for(i=0;i<8;i++)
	{
		CSB_TX( Bit_SET );
		Delay_us(12);
		CSB_TX( Bit_RESET );
		Delay_us(12);
	}
}
/* end of file */
