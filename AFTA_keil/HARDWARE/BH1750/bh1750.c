#include "bh1750.h"
#include "delay.h"

/* ---------- BH1750 command defines ---------- */
#define BH1750_ON    0x01    /* power on */
#define BH1750_RSET  0x07    /* reset data register */
#define BH1750_ONE   0x20    /* one-time H-Resolution mode */

/* ---------- Bit-bang I2C on PA2(SCL), PA3(SDA) ---------- */
#define BH_SCL_H     GPIOA->BSRR = GPIO_Pin_2
#define BH_SCL_L     GPIOA->BRR  = GPIO_Pin_2
#define BH_SDA_H     GPIOA->BSRR = GPIO_Pin_3
#define BH_SDA_L     GPIOA->BRR  = GPIO_Pin_3
#define BH_SDA_I     (GPIOA->IDR & GPIO_Pin_3)

/****************************************************************
 * Set SDA to Open-Drain output
 ****************************************************************/
static void BH_SDA_OUT(void)
{
    GPIO_InitTypeDef GPIO_InitStructure;
    GPIO_InitStructure.GPIO_Pin   = GPIO_Pin_3;
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_InitStructure.GPIO_Mode  = GPIO_Mode_Out_OD;
    GPIO_Init(GPIOA, &GPIO_InitStructure);
}

/****************************************************************
 * Set SDA to Floating input
 ****************************************************************/
static void BH_SDA_IN(void)
{
    GPIO_InitTypeDef GPIO_InitStructure;
    GPIO_InitStructure.GPIO_Pin   = GPIO_Pin_3;
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_InitStructure.GPIO_Mode  = GPIO_Mode_IN_FLOATING;
    GPIO_Init(GPIOA, &GPIO_InitStructure);
}

/****************************************************************
 * Initialise I2C pins (PA2=SCL, PA3=SDA) as Push-Pull
 * (same as reference SoftIIC init)
 ****************************************************************/
static void BH_I2C_Init(void)
{
    GPIO_InitTypeDef GPIO_InitStructure;
    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOA, ENABLE);

    GPIO_InitStructure.GPIO_Pin   = GPIO_Pin_2 | GPIO_Pin_3;
    GPIO_InitStructure.GPIO_Mode  = GPIO_Mode_Out_PP;
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(GPIOA, &GPIO_InitStructure);

    BH_SDA_H;
    BH_SCL_H;
}

/****************************************************************
 * Restore pins to Open-Drain (match SMBus mode, so MLX90614 works)
 ****************************************************************/
static void BH_I2C_Restore(void)
{
    GPIO_InitTypeDef GPIO_InitStructure;
    GPIO_InitStructure.GPIO_Pin   = GPIO_Pin_2 | GPIO_Pin_3;
    GPIO_InitStructure.GPIO_Mode  = GPIO_Mode_Out_OD;
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(GPIOA, &GPIO_InitStructure);

    BH_SDA_H;
    BH_SCL_H;
}

/****************************************************************
 * Generate I2C START condition
 ****************************************************************/
static void BH_I2C_Start(void)
{
    BH_SDA_OUT();
    BH_SDA_H;
    BH_SCL_H;
    Delay_us(4);
    BH_SDA_L;
    Delay_us(4);
    BH_SCL_L;
}

/****************************************************************
 * Generate I2C STOP condition
 ****************************************************************/
static void BH_I2C_Stop(void)
{
    BH_SDA_OUT();
    BH_SCL_L;
    BH_SDA_L;
    Delay_us(4);
    BH_SCL_H;
    BH_SDA_H;
    Delay_us(4);
}

/****************************************************************
 * Wait for ACK (from reference with timeout)
 * Returns 0 = ACK received, 1 = NACK/timeout
 ****************************************************************/
static uint8_t BH_I2C_Wait_Ack(void)
{
    uint8_t err = 0;
    BH_SDA_OUT();
    BH_SDA_H;
    Delay_us(1);
    BH_SCL_H;
    Delay_us(1);
    BH_SDA_IN();
    while (BH_SDA_I)
    {
        err++;
        if (err > 250)
        {
            BH_I2C_Stop();
            return 1;
        }
    }
    BH_SCL_L;
    return 0;
}

/****************************************************************
 * Send ACK
 ****************************************************************/
static void BH_I2C_Ack(void)
{
    BH_SCL_L;
    BH_SDA_OUT();
    BH_SDA_L;
    Delay_us(2);
    BH_SCL_H;
    Delay_us(2);
    BH_SCL_L;
}

/****************************************************************
 * Send NACK
 ****************************************************************/
static void BH_I2C_NAck(void)
{
    BH_SCL_L;
    BH_SDA_OUT();
    BH_SDA_H;
    Delay_us(2);
    BH_SCL_H;
    Delay_us(2);
    BH_SCL_L;
}

/****************************************************************
 * Send one byte (MSB first)
 ****************************************************************/
static void BH_I2C_Send_Byte(uint8_t txd)
{
    uint8_t t;
    BH_SDA_OUT();
    BH_SCL_L;
    for (t = 0; t < 8; t++)
    {
        if (txd & 0x80)
            BH_SDA_H;
        else
            BH_SDA_L;
        txd <<= 1;
        Delay_us(2);
        BH_SCL_H;
        Delay_us(2);
        BH_SCL_L;
        Delay_us(2);
    }
}

/****************************************************************
 * Read one byte (MSB first), send ACK(1) or NACK(0)
 ****************************************************************/
static uint8_t BH_I2C_Read_Byte(uint8_t ack)
{
    uint8_t i, receive = 0;
    BH_SDA_IN();
    for (i = 0; i < 8; i++)
    {
        BH_SCL_L;
        Delay_us(2);
        BH_SCL_H;
        receive <<= 1;
        if (BH_SDA_I)
            receive++;
        Delay_us(1);
    }
    if (ack)
        BH_I2C_Ack();
    else
        BH_I2C_NAck();
    return receive;
}

/****************************************************************
 * Write one command byte to BH1750
 ****************************************************************/
static void BH1750_WriteCmd(uint8_t cmd)
{
    BH_I2C_Start();
    BH_I2C_Send_Byte(BH1750_Addr + 0);   /* addr + write */
    BH_I2C_Wait_Ack();
    BH_I2C_Send_Byte(cmd);
    BH_I2C_Wait_Ack();
    BH_I2C_Stop();
    Delay_ms(5);
}

/****************************************************************
 * Read 2-byte light data from BH1750
 ****************************************************************/
static uint16_t BH1750_ReadData(void)
{
    uint8_t hi, lo;
    uint16_t raw;

    BH_I2C_Start();
    BH_I2C_Send_Byte(BH1750_Addr + 1);   /* addr + read */
    BH_I2C_Wait_Ack();
    hi = BH_I2C_Read_Byte(1);             /* ACK (more to read) */
    lo = BH_I2C_Read_Byte(0);             /* NACK (last byte) */
    BH_I2C_Stop();
    Delay_ms(5);

    raw = ((uint16_t)hi << 8) | lo;
    return (uint16_t)((float)raw / 1.2f + 0.5f);
}

/****************************************************************
 * Initialise BH1750
 ****************************************************************/
void BH1750_Init(void)
{
    BH_I2C_Init();
    BH1750_WriteCmd(BH1750_ON);    /* power on */
    BH1750_WriteCmd(BH1750_RSET);  /* reset */
    BH_I2C_Restore();              /* restore Open-Drain for SMBus */
}

/****************************************************************
 * Perform one-shot H-Resolution measurement and return lux
 ****************************************************************/
uint16_t BH1750_ReadLight(void)
{
    uint16_t lux;

    BH_I2C_Init();
    BH1750_WriteCmd(BH1750_ONE);   /* one-time H-resolution */
    Delay_ms(180);                  /* >=120ms measurement time */
    lux = BH1750_ReadData();
    BH_I2C_Restore();               /* restore Open-Drain for SMBus */

    return lux;
}
