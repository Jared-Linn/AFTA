#ifndef __WS2812_H
#define __WS2812_H

#include "stm32f10x.h"

#define WS2812_PORT_CLK     RCC_APB2Periph_GPIOA
#define WS2812_PORT         GPIOA
#define WS2812_PORT_PIN     GPIO_Pin_0

void WS2812_Init(void);
void WS2812_SetRGB(uint8_t r, uint8_t g, uint8_t b);
void WS2812_Off(void);

#endif
#ifndef __WS2812_H
#define __WS2812_H

#include "sys.h"

#define WS2812_PORT_CLK     RCC_APB2Periph_GPIOA
#define WS2812_PORT         GPIOA
#define WS2812_PORT_PIN     GPIO_Pin_0

void WS2812_Init(void);
void WS2812_SetRGB(uint8_t r, uint8_t g, uint8_t b);
void WS2812_Off(void);

#endif
