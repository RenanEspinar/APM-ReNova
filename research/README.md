# APM-ReNova · Datos experimentales y análisis de rendimiento

**Renan Andres Espinar Saavedra · La Paz, Bolivia**  
Artículo en preparación. El estudio compara ArduCopter 3.2.1 con RC15 sobre ATmega2560. RC16 amplía la serie de compilaciones y aporta un [registro audiovisual](../media/RC16/). Las mediciones temporales en hardware siguen pendientes.

## Presupuesto de memoria

![Capacidad restante por compilación](resources.svg)

| Versión | Flash usada (B) | Flash libre (B) | SRAM estática (B) | CI |
|---|---:|---:|---:|---|
| 3.2.1 | 243698 | 10254 | 5621 | [48954351991](https://github.com/RenanEspinar/APM-ReNova/actions/runs/48954351991) |
| RC1 | 245232 | 8720 | 5638 | [48975254941](https://github.com/RenanEspinar/APM-ReNova/actions/runs/48975254941) |
| RC12 | 250472 | 3480 | 5646 | [49110382493](https://github.com/RenanEspinar/APM-ReNova/actions/runs/49110382493) |
| RC14 | 252006 | 1946 | 5665 | [49129867672](https://github.com/RenanEspinar/APM-ReNova/actions/runs/49129867672) |
| RC15 | 252578 | 1374 | 5668 | [49142306787](https://github.com/RenanEspinar/APM-ReNova/actions/runs/49142306787) |
| RC16 | 253022 | 930 | 5682 | [51133106243](https://github.com/RenanEspinar/APM-ReNova/actions/runs/51133106243) |

[Datos originales](datos_memoria.csv) · [Serie con RC16](builds.csv)

El enlazador permite calcular flash como .text + .data y SRAM estática como .data + .bss + .noinit. De los 256 KiB de flash se reservan 8 KiB para arranque. RC16 ocupa el 99,63 % del área de aplicación. Respecto de 3.2.1 añade 9324 B de flash y 61 B de SRAM estática. Quedan 2510 B para pila y memoria dinámica antes de ejecutar el programa. Las opciones de compilación varían entre la referencia y las candidatas.

![Porcentaje de memoria ocupada hasta RC15](figures/Figura_04_memoria.jpg)

## Arquitectura y prototipo

![Ilustraciones del F450 y el módulo GNSS](figures/Figura_01_hardware_ilustrativo.jpg)

Reconstrucciones generadas con IA para ilustrar el montaje. El registro del vuelo se conserva por separado.

![Arquitectura de RC15](figures/Figura_02_arquitectura.jpg)

La integración conserva el control de ArduCopter 3.2.1. En USB se reconocen tramas MAVLink 2 para operaciones seleccionadas, con validación de mensajes y reutilización de manejadores existentes. La UART de telemetría conserva MAVLink 1. El trabajo incluye adaptación al MS5607 y calibración de seis posiciones.

![Perfil 7 de remapeo](figures/Figura_03_remapeo.jpg)

RN_MOT_MAP selecciona al arrancar una de 24 permutaciones. El perfil 7 asigna los motores lógicos 1–4 a OUT2, OUT1, OUT4 y OUT3. La geometría del mezclador permanece intacta.

## Calibración y pruebas de software

![Nivelación fallida en RC11 y completada en RC12](figures/Figura_06_captura.jpg)

![Seis posiciones y telemetría en RC12](figures/Figura_05_captura.jpg)

El estudio de RC15 documenta 186 identificadores EEPROM conservados, 17 archivos originales modificados y 1806 intactos. Los recuentos siguientes corresponden a pruebas de software de distinto alcance.

| Ensayo RC15 | Cobertura |
|---|---:|
| Modos y máscaras | 63 744 casos |
| Transferencia sintética de parámetros | 27 sesiones, 7488 entradas objetivo |
| Cálculo barométrico | 3612 vectores |
| Acceso a salidas del mezclador | 192 comprobaciones |

[Fuentes de RC15](https://github.com/RenanEspinar/APM-ReNova/tree/0e960e579c961a7df7f75db2e12cf7d97d41bbe2) · [Fuentes de RC16](https://github.com/RenanEspinar/APM-ReNova/tree/0da3835eca141660aeaa68b2c16801644b267517)

## Respuesta PWM de banco · RC15

![PWM por salida en microsegundos](figures/Figura_07_pwm.jpg)

Con cabeceo de −18,10° y alabeo de −2,57°, las salidas delanteras OUT2 y OUT4 promediaron 1416,5 µs. Las traseras OUT1 y OUT3 promediaron 1247 µs. La diferencia fue **+169,5 µs**. Una sola captura permite comparar órdenes simultáneas. Para estimar ganancia, oscilación o tiempo de establecimiento se necesitan series temporales.

[Valores transcritos](datos_pwm.csv)

![Lectura original de Mission Planner](figures/Figura_08_captura.jpg)

## Análisis de rendimiento en preparación

A 16 MHz y 100 Hz nominales, cada periodo de 10 ms dispone teóricamente de 160 000 ciclos. Falta medir cuánto consume el firmware. El protocolo previsto compara las versiones en la misma placa con parámetros, tráfico y sensores equivalentes.

- Registrar duración de cada iteración, mediana, percentil 99 y fracción que excede 10 ms.
- Medir carga del planificador, margen mínimo de pila y latencia de telemetría bajo tasas de mensajes controladas.
- Sin hélices, medir el intervalo entre el umbral de CH7 y la caída de la última salida PWM a mínimo.
- Sincronizar video y telemetría para analizar error angular, vibración y estabilidad. Documentar pérdidas de muestras y repeticiones.

El despegue de aproximadamente 0,20 m corresponde a RC15 y fue estimado por el piloto. No se atribuye esa altura a RC16.
