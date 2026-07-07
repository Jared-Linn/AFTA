/*
 * USART + IR Temp (MLX90614) + Ultrasonic (HC-SR04) + RGB (WS2812) + Servo
 * PA2,PA3: SMBus/I2C (MLX90614)
 * PA0: WS2812  PA1: Servo(TIM2_CH2)
 * PB10: Ultrasonic Trig  PB11: Ultrasonic Echo
 * OLED: PB8,PB9,PE1,PE2,PE3
 * Protocol: 55 CMD [DATA...] BB  @115200 8N1
 *  CMD=00:ReadTemp  01:ReadDist  02:SetRGB(R,G,B)  03:SetServo(ang)  04:RGBoff
 */
#include <stm32f10x.h>
#include "delay.h"
#include "usart.h"
#include "mlx90614.h"
#include "UltrasonicWave.h"
#include "WS2812.h"
#include "SteerGear.h"
#include "oled.h"
#include "stdio.h"

int fputc(int ch, FILE *f)
{
    USART_SendData(USART1, ch);
    while (USART_GetFlagStatus(USART1, USART_FLAG_TC) == RESET);
    return ch;
}

int main(void)
{
    float temperature = 0.0f;
    char disp_buf[24];

    Delay_Init();
    NVIC_PriorityGroupConfig(NVIC_PriorityGroup_2);
    USART1_Configure(115200);

    SMBus_Init();
    WS2812_Init();
    TIM2_PWM_Init(199, 71999);

    /* Init ultrasonic: TIM3 1MHz, PB10=Trig PB11=Echo with EXTI11 */
    Tran_Timerx_Software_Init(10, 71);
    Tran_EXTI_Init();

    OLED_Init();
    OLED_Clear();
    OLED_Show_Str(16, 0, "AFTA", 16);
    OLED_Show_Str(16, 2, "AI-3-1", 16);
    OLED_Show_Str(8,  4, "Temp:     C", 16);
    OLED_Show_Str(8,  6, "Dist:    cm", 16);

    printf("\r\n=== STM32 Multi-Sensor Demo (Ultrasonic) ===\r\n");
    printf("CMD:55 00->Temp  55 01->Dist  55 02 R G B->RGB  55 03 ang->Servo  55 04->RGBoff\r\n\r\n");

    while (1)
    {
        if (USART1_Frame_Ready)
        {
            USART1_Frame_Ready = 0;
            USART1_Frame_Index = 0;

            if (USART1_Rx_Frame[0] == 0x55 && USART1_Rx_Frame[7] == 0xBB)
            {
                uint8_t cmd = USART1_Rx_Frame[1];

                switch (cmd)
                {
                case 0x00:
                    temperature = SMBus_ReadTemp();
                    printf("T:%.1fC\r\n", temperature);
                    sprintf(disp_buf, "Temp:%5.1fC", temperature);
                    OLED_Show_Str(8, 4, disp_buf, 16);
                    break;

                case 0x01:
                {
                    Tran();
                    Delay_ms(60);
                    printf("D:%.1fcm\r\n", dis/10.0);
                    sprintf(disp_buf, "Dist:%5.1fcm", dis/10.0);
                    OLED_Show_Str(8, 6, disp_buf, 16);
                    break;
                }

                case 0x02:
                    WS2812_SetRGB(USART1_Rx_Frame[2],
                                  USART1_Rx_Frame[3],
                                  USART1_Rx_Frame[4]);
                    printf("RGB:OK (%02X%02X%02X)\r\n",
                           USART1_Rx_Frame[2],
                           USART1_Rx_Frame[3],
                           USART1_Rx_Frame[4]);
                    break;

                case 0x03:
                {
                    int16_t angle = (int16_t)USART1_Rx_Frame[2];
                    if (angle > 90) angle = 90;
                    SteerGear_PWM(angle);
                    printf("SERVO:%d\r\n", angle);
                    break;
                }

                case 0x04:
                    WS2812_Off();
                    printf("RGB:OFF\r\n");
                    break;

                case 0x05:
                {
                    Tran();
                    Delay_ms(60);
                    printf("D2:%.1fcm\r\n", dis/10.0);
                    sprintf(disp_buf, "Dist:%5.1fcm", dis/10.0);
                    OLED_Show_Str(8, 6, disp_buf, 16);
                    break;
                }

                default:
                    printf("ERR:0x%02X\r\n", cmd);
                    break;
                }
            }
        }

        {
            static uint16_t tick = 0;
            if (++tick >= 200)
            {
                tick = 0;
                temperature = SMBus_ReadTemp();
                sprintf(disp_buf, "Temp:%5.1fC", temperature);
                OLED_Show_Str(8, 4, disp_buf, 16);

                Tran();
                sprintf(disp_buf, "Dist:%5.1fcm", dis/10.0);
                OLED_Show_Str(8, 6, disp_buf, 16);
            }
        }

        Delay_ms(1);
    }
}
