#ifndef __BH1750_2_H__
#define __BH1750_2_H__

#include "stm32f10x.h"

#define BH1750_2_Addr  0x46

void BH1750_2_Init(void);
uint16_t BH1750_2_ReadLight(void);

#endif
