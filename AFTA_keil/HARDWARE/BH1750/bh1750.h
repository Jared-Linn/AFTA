#ifndef __BH1750_H__
#define __BH1750_H__

#include "stm32f10x.h"

#define BH1750_Addr  0x46

void BH1750_Init(void);
uint16_t BH1750_ReadLight(void);

#endif
