/* Independent ADC bench diagnostic for ATmega2560, 16 MHz.
 * No actuator outputs, no flight logic, no EEPROM writes.
 * Serial UART0: 115200 baud, 8N1. ADC uses AVCC reference.
 */
#define F_CPU 16000000UL
#include <avr/io.h>
#include <util/delay.h>
#include <stdint.h>

static void putc0(char c) {
    while (!(UCSR0A & _BV(UDRE0))) {}
    UDR0 = c;
}
static void puts0(const char *s) { while (*s) putc0(*s++); }
static void number(uint16_t v) {
    char b[5]; uint8_t n=0;
    do { b[n++]=(char)('0'+v%10); v/=10; } while(v);
    while(n) putc0(b[--n]);
}
static uint16_t convert(void) {
    ADCSRA |= _BV(ADSC);
    while (ADCSRA & _BV(ADSC)) {}
    return ADC;
}
static uint16_t sample(uint8_t ch) {
    ADCSRB = (ch & 8) ? _BV(MUX5) : 0;
    ADMUX = _BV(REFS0) | (ch & 7);
    _delay_ms(2);
    (void)convert(); (void)convert();
    uint32_t sum=0;
    for(uint8_t i=0;i<32;i++) sum+=convert();
    return (sum+16)/32;
}
int main(void) {
    /* ADC pins high impedance, no internal pullups. Other outputs remain at reset. */
    DDRF=0; PORTF=0; DDRK=0; PORTK=0;
    DIDR0=0xff; DIDR2=0xff;
    UCSR0A=_BV(U2X0);
    UBRR0=16;
    UCSR0B=_BV(TXEN0);
    UCSR0C=_BV(UCSZ01)|_BV(UCSZ00);
    ADCSRA=_BV(ADEN)|_BV(ADPS2)|_BV(ADPS1)|_BV(ADPS0);
    puts0("\r\nReNova ADC diagnostic - BENCH ONLY\r\n");
    puts0("ADC raw 0..1023; millivolts estimated assuming AVCC=5000mV.\r\n");
    while(1) {
        for(uint8_t i=0;i<16;i++) {
            uint16_t raw=sample(i);
            puts0("A"); number(i); puts0("="); number(raw);
            puts0(" ("); number(((uint32_t)raw*5000+512)/1024); puts0("mV) ");
            if((i&3)==3) puts0("\r\n");
        }
        puts0("---\r\n");
        _delay_ms(1000);
    }
}
