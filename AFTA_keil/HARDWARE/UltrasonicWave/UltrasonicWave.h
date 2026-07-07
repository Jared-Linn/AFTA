#ifndef __UltrasonicWave_H
#define	__UltrasonicWave_H

#include "stm32f10x.h"

/* PB10 = Trig output, PB11 = Echo input (replaces BH1750_2 on PB10/PB11) */
#define CSB_TX(X)   GPIO_WriteBit( GPIOB , GPIO_Pin_10 , (BitAction)X)

extern uint32_t real_time;
extern uint32_t status;
extern float dis;

void Tran(void);
void Tran_Timerx_Software_Init(uint16_t arr,uint16_t psc);
void Tran_EXTI_Init(void);

#endif /* __UltrasonicWave_H */
