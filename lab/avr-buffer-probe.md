# AVR buffer and streaming CRC feasibility probe

2026-12-10. Experimental, synthetic data only. Not a MAVLink implementation or flight firmware. No UART or actuators. Upstream baseline: [ArduCopter 3.2.1 GCS_MAVLink.h](https://github.com/ArduPilot/ardupilot/blob/03373d35c29d299356a3d80f262f335e8f100814/libraries/GCS_MAVLink/GCS_MAVLink.h), which already sets two buffers and a 104-byte maximum payload for APM1/2 and uses AVR CRC and PROGMEM. See also https://mavlink.io/en/about/faq.html and https://github.com/okalachev/mavlink-arduino.

## Method and measured results
Clang 17.0.0 cross-compiled relocatable AVR objects using `--target=avr -mmcu=atmega2560 -ffreestanding` and `size -A`; no AVR execution or full firmware link. `.text` and `.bss` below are isolated object section sizes, not total flight firmware Flash or SRAM and exclude stack/heap. The staged variants retain input data; the streaming variant retains only CRC and count, so it cannot replace a general message buffer.

| Capacity | Channels | Streaming | .bss B | .text -O2 B | .text -Os B | .text -Oz B |
|---:|---:|---:|---:|---:|---:|---:|
|255|4|0|1032|326|324|306|
|255|2|0|516|326|324|306|
|104|2|0|212|290|288|268|
|104|2|1|8|206|204|204|

Native GCC shared libraries passed 1000 randomized interleaved channel test cases per configuration (4000 cases total), comparing CRC with independent bitwise reflected polynomial 0x8408, initialized to 0xffff, plus boundary/invalid-channel rejection. Seed 20261210. No on-target timing or stack measurements.

## Reproduction source: buffer_probe.c
```c
typedef unsigned char u8;
typedef unsigned short u16;
#ifndef CAP
#define CAP 104
#endif
#ifndef CHANNELS
#define CHANNELS 2
#endif
#ifndef STREAM
#define STREAM 0
#endif
#if STREAM
struct state {u16 crc; u16 count;};
static volatile struct state slots[CHANNELS];
#else
struct state {u8 bytes[CAP]; u16 count;};
static volatile struct state slots[CHANNELS];
#endif
static u16 step(u16 c,u8 d){u8 t=(u8)(d ^ (u8)c);t=(u8)(t^(t<<4));return (u16)((c>>8)^((u16)t<<8)^((u16)t<<3)^(t>>4));}
void reset(u8 ch){if(ch>=CHANNELS)return; slots[ch].count=0;
#if STREAM
slots[ch].crc=0xffff;
#endif
}
int feed(u8 ch,u8 d){if(ch>=CHANNELS||slots[ch].count>=CAP)return 0;
#if STREAM
slots[ch].crc=step(slots[ch].crc,d);
#else
slots[ch].bytes[slots[ch].count]=d;
#endif
slots[ch].count++;return 1;}
u16 finish(u8 ch){if(ch>=CHANNELS)return 0;
#if STREAM
return slots[ch].crc;
#else
u16 c=0xffff;for(u16 i=0;i<slots[ch].count;i++)c=step(c,slots[ch].bytes[i]);return c;
#endif
}
```

## Reproduction test: run_probe.py
```python
import subprocess,ctypes,random,pathlib
p=pathlib.Path('.'); r=random.Random(20261210)
for cap,ch,stream in [(255,4,0),(255,2,0),(104,2,0),(104,2,1)]:
 flags=[f'-DCAP={cap}',f'-DCHANNELS={ch}',f'-DSTREAM={stream}']; tag=f'{cap}_{ch}_{stream}'
 subprocess.run(['gcc','-shared','-fPIC','-O2',*flags,'buffer_probe.c','-o',f'{tag}.so'],check=True)
 lib=ctypes.CDLL(str(p.resolve()/f'{tag}.so'));lib.finish.restype=ctypes.c_ushort
 for n in range(1000):
  payloads=[r.randbytes(r.randrange(cap+1)) for _ in range(ch)]
  for i in range(ch):lib.reset(i)
  for j in range(max(map(len,payloads),default=0)):
   for i,b in enumerate(payloads):
    if j<len(b):assert lib.feed(i,b[j])==1
  for i,b in enumerate(payloads):
   c=65535
   for x in b:
    c^=x
    for _ in range(8): c=(c>>1)^(0x8408 if c&1 else 0)
   assert lib.finish(i)==c
  lib.reset(0)
  for _ in range(cap):assert lib.feed(0,42)==1
  assert lib.feed(0,42)==0
  assert lib.feed(ch,42)==0
 for opt in ['-O2','-Os','-Oz']:
  out=f'{tag}_{opt[1:]}.o';subprocess.run(['clang','--target=avr','-mmcu=atmega2560','-ffreestanding',opt,*flags,'-c','buffer_probe.c','-o',out],check=True)
  print(tag,opt,subprocess.check_output(['size','-A',out],text=True))
```

## Next gate
Reproduce original complete AVR build using appropriate historical AVR-GCC/avr-libc; measure linked Flash, SRAM static use, peak stack/heap and timing before integrating any change. Audit the exact historical dialect, message limits, and concurrent channels. Compare a pinned upstream MAVLink 2 implementation with a restricted test-only port in simulation/bench, with no flight or actuator control. Preserve the original safety behavior. This experiment does not establish full compatibility or prove a native port fits. Assembly is not justified absent profiling.
