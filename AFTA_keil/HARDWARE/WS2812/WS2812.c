#include "WS2812.h"
#include "delay.h"

/****************************************************************
 * WS2812 delay - exact match to reference (non-volatile, do-while)
 ****************************************************************/
static void WS2812_Delay(uint8_t nns)
{
    uint8_t i;
    i = nns;
    do
    {
        ;
    } while(--i);
}

static void WS2812_Set_1(void)
{
    WS2812_PORT->BSRR = WS2812_PORT_PIN;
    WS2812_Delay(5);
    WS2812_PORT->BRR = WS2812_PORT_PIN;
}

static void WS2812_Set_0(void)
{
    WS2812_PORT->BSRR = WS2812_PORT_PIN;
    WS2812_Delay(1);
    WS2812_PORT->BRR = WS2812_PORT_PIN;
    WS2812_Delay(2);
}

static void WS2812_Reset(void)
{
    WS2812_PORT->BRR = WS2812_PORT_PIN;
    Delay_us(60);
}

/****************************************************************
 * Initialise WS2812 GPIO (PA0, Push-Pull, 50MHz)
 ****************************************************************/
void WS2812_Init(void)
{
    GPIO_InitTypeDef GPIO_InitStructure;
    RCC_APB2PeriphClockCmd(WS2812_PORT_CLK, ENABLE);

    GPIO_InitStructure.GPIO_Pin   = WS2812_PORT_PIN;
    GPIO_InitStructure.GPIO_Mode  = GPIO_Mode_Out_PP;
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(WS2812_PORT, &GPIO_InitStructure);

    WS2812_Reset();
}

/****************************************************************
 * Send 24-bit G8R8B8 data to WS2812 (format: G8R8B8)
 * r/g/b: 0-255
 ****************************************************************/
void WS2812_SetRGB(uint8_t r, uint8_t g, uint8_t b)
{
    uint32_t grb = ((uint32_t)g << 16) | ((uint32_t)r << 8) | b;
    int8_t i;

    WS2812_Reset();
    for (i = 23; i >= 0; i--)
    {
        if (grb & (1UL << i))
            WS2812_Set_1();
        else
            WS2812_Set_0();
    }
}

/****************************************************************
 * Turn off LED (send all zeros)
 ****************************************************************/
void WS2812_Off(void)
{
    WS2812_SetRGB(0, 0, 0);
}
