#include "bh1750_2.h"
#include "delay.h"

/* ---------- BH1750 command defines ---------- */
#define BH1750_2_ON    0x01    /* power on */
#define BH1750_2_RSET  0x07    /* reset data register */
#define BH1750_2_ONE   0x20    /* one-time H-Resolution mode */

/* ---------- Bit-bang I2C on PB10(SCL), PB11(SDA) ---------- */
#define BH2_SCL_H     GPIOB->BSRR = GPIO_Pin_10
#define BH2_SCL_L     GPIOB->BRR  = GPIO_Pin_10
#define BH2_SDA_H     GPIOB->BSRR = GPIO_Pin_11
#define BH2_SDA_L     GPIOB->BRR  = GPIO_Pin_11
#define BH2_SDA_I     (GPIOB->IDR & GPIO_Pin_11)

/****************************************************************
 * Set SDA to Open-Drain output
 ****************************************************************/
static void BH2_SDA_OUT(void)
{
    GPIO_InitTypeDef GPIO_InitStructure;
    GPIO_InitStructure.GPIO_Pin   = GPIO_Pin_11;
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_InitStructure.GPIO_Mode  = GPIO_Mode_Out_OD;
    GPIO_Init(GPIOB, &GPIO_InitStructure);
}

/****************************************************************
 * Set SDA to Floating input
 ****************************************************************/
static void BH2_SDA_IN(void)
{
    GPIO_InitTypeDef GPIO_InitStructure;
    GPIO_InitStructure.GPIO_Pin   = GPIO_Pin_11;
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_InitStructure.GPIO_Mode  = GPIO_Mode_IN_FLOATING;
    GPIO_Init(GPIOB, &GPIO_InitStructure);
}

/****************************************************************
 * Initialise I2C pins (PB10=SCL, PB11=SDA) as Push-Pull
 ****************************************************************/
static void BH2_I2C_Init(void)
{
    GPIO_InitTypeDef GPIO_InitStructure;
    RCC_APB2PeriphClockCmd(RCC_APB2Periph_GPIOB, ENABLE);

    GPIO_InitStructure.GPIO_Pin   = GPIO_Pin_10 | GPIO_Pin_11;
    GPIO_InitStructure.GPIO_Mode  = GPIO_Mode_Out_PP;
    GPIO_InitStructure.GPIO_Speed = GPIO_Speed_50MHz;
    GPIO_Init(GPIOB, &GPIO_InitStructure);

    BH2_SDA_H;
    BH2_SCL_H;
}

/****************************************************************
 * Generate I2C START condition
 ****************************************************************/
static void BH2_I2C_Start(void)
{
    BH2_SDA_OUT();
    BH2_SDA_H;
    BH2_SCL_H;
    Delay_us(4);
    BH2_SDA_L;
    Delay_us(4);
    BH2_SCL_L;
}

/****************************************************************
 * Generate I2C STOP condition
 ****************************************************************/
static void BH2_I2C_Stop(void)
{
    BH2_SDA_OUT();
    BH2_SCL_L;
    BH2_SDA_L;
    Delay_us(4);
    BH2_SCL_H;
    BH2_SDA_H;
    Delay_us(4);
}

/****************************************************************
 * Wait for ACK (with timeout)
 * Returns 0 = ACK received, 1 = NACK/timeout
 ****************************************************************/
static uint8_t BH2_I2C_Wait_Ack(void)
{
    uint8_t err = 0;
    BH2_SDA_OUT();
    BH2_SDA_H;
    Delay_us(1);
    BH2_SCL_H;
    Delay_us(1);
    BH2_SDA_IN();
    while (BH2_SDA_I)
    {
        err++;
        if (err > 250)
        {
            BH2_I2C_Stop();
            return 1;
        }
    }
    BH2_SCL_L;
    return 0;
}

/****************************************************************
 * Send ACK
 ****************************************************************/
static void BH2_I2C_Ack(void)
{
    BH2_SCL_L;
    BH2_SDA_OUT();
    BH2_SDA_L;
    Delay_us(2);
    BH2_SCL_H;
    Delay_us(2);
    BH2_SCL_L;
}

/****************************************************************
 * Send NACK
 ****************************************************************/
static void BH2_I2C_NAck(void)
{
    BH2_SCL_L;
    BH2_SDA_OUT();
    BH2_SDA_H;
    Delay_us(2);
    BH2_SCL_H;
    Delay_us(2);
    BH2_SCL_L;
}

/****************************************************************
 * Send one byte (MSB first)
 ****************************************************************/
static void BH2_I2C_Send_Byte(uint8_t txd)
{
    uint8_t t;
    BH2_SDA_OUT();
    BH2_SCL_L;
    for (t = 0; t < 8; t++)
    {
        if (txd & 0x80)
            BH2_SDA_H;
        else
            BH2_SDA_L;
        txd <<= 1;
        Delay_us(2);
        BH2_SCL_H;
        Delay_us(2);
        BH2_SCL_L;
        Delay_us(2);
    }
}

/****************************************************************
 * Read one byte (MSB first), send ACK(1) or NACK(0)
 ****************************************************************/
static uint8_t BH2_I2C_Read_Byte(uint8_t ack)
{
    uint8_t i, receive = 0;
    BH2_SDA_IN();
    for (i = 0; i < 8; i++)
    {
        BH2_SCL_L;
        Delay_us(2);
        BH2_SCL_H;
        receive <<= 1;
        if (BH2_SDA_I)
            receive++;
        Delay_us(1);
    }
    if (ack)
        BH2_I2C_Ack();
    else
        BH2_I2C_NAck();
    return receive;
}

/****************************************************************
 * Write one command byte to BH1750 (second sensor on PB10/PB11)
 ****************************************************************/
static void BH1750_2_WriteCmd(uint8_t cmd)
{
    BH2_I2C_Start();
    BH2_I2C_Send_Byte(BH1750_2_Addr + 0);   /* addr + write */
    BH2_I2C_Wait_Ack();
    BH2_I2C_Send_Byte(cmd);
    BH2_I2C_Wait_Ack();
    BH2_I2C_Stop();
    Delay_ms(5);
}

/****************************************************************
 * Read 2-byte light data from BH1750 (second sensor)
 ****************************************************************/
static uint16_t BH1750_2_ReadData(void)
{
    uint8_t hi, lo;
    uint16_t raw;

    BH2_I2C_Start();
    BH2_I2C_Send_Byte(BH1750_2_Addr + 1);   /* addr + read */
    BH2_I2C_Wait_Ack();
    hi = BH2_I2C_Read_Byte(1);             /* ACK (more to read) */
    lo = BH2_I2C_Read_Byte(0);             /* NACK (last byte) */
    BH2_I2C_Stop();
    Delay_ms(5);

    raw = ((uint16_t)hi << 8) | lo;
    return (uint16_t)((float)raw / 1.2f + 0.5f);
}

/****************************************************************
 * Initialise BH1750 (second sensor on PB10/PB11)
 ****************************************************************/
void BH1750_2_Init(void)
{
    BH2_I2C_Init();
    BH1750_2_WriteCmd(BH1750_2_ON);    /* power on */
    BH1750_2_WriteCmd(BH1750_2_RSET);  /* reset */
}

/****************************************************************
 * Perform one-shot H-Resolution measurement and return lux
 ****************************************************************/
uint16_t BH1750_2_ReadLight(void)
{
    uint16_t lux;

    BH2_I2C_Init();
    BH1750_2_WriteCmd(BH1750_2_ONE);   /* one-time H-resolution */
    Delay_ms(180);                      /* >=120ms measurement time */
    lux = BH1750_2_ReadData();

    return lux;
}
