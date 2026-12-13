# RC11 Full — instalación y pruebas físicas

**Candidato experimental de banco. No autorizado para vuelo.**

Firmware: `APM-ReNova-rc11-Full-MS5607.hex`.
Objetivo: APM2/ATmega2560, QUAD, barómetro MS5607.
SHA-256 final: `491d7c8463fe68bde1a428cd8e857ec12c9b441a33881d85d740026f54f8a528`.

## 1. Preparación

Retira las hélices. Desconecta la alimentación de potencia de motores/ESC. Para medir señales utiliza analizador lógico u osciloscopio; no conectes motores para comprobar únicamente la lógica.

Registra placa/revisión, barómetro confirmado, GPS, receptor, módulo de potencia, fuente/tensión, cable USB, versión exacta de Mission Planner, Windows y puerto COM. COM14 es solo el puerto usado previamente: comprueba el actual.

Exporta todos los parámetros desde Mission Planner. Conserva ese archivo, el HEX anterior y su hash. Cierra Mission Planner antes de usar avrdude o el capturador. No borres EEPROM ni reprogrames bootloader como parte rutinaria de esta actualización.

Comprueba el hash en PowerShell:

```powershell
Get-FileHash .\APM-ReNova-rc11-Full-MS5607.hex -Algorithm SHA256
```

Carga y verifica, sustituyendo COM14 si corresponde:

```powershell
avrdude -p m2560 -c wiring -P COM14 -b 115200 -D -U flash:w:APM-ReNova-rc11-Full-MS5607.hex:i
avrdude -p m2560 -c wiring -P COM14 -b 115200 -D -U flash:v:APM-ReNova-rc11-Full-MS5607.hex:i
```

Guarda la salida completa. No uses -V, porque desactiva la verificación. Los comandos no solicitan escritura de EEPROM. Repite carga/verificación una segunda vez como indica la puerta de validación RC10. Si falla, detén la prueba y conserva el log; no cambies fuses ni borres configuración para ocultar el fallo.

## 2. Primer arranque y configuración

Confirma el mensaje `ArduCopter V3.2.1 ReNova RC11 Full`. Exporta otra vez los parámetros y compara con la copia previa. Debe aparecer `RENOVA_USB_V2`; los parámetros previos no deben cambiar inesperadamente.

El valor predeterminado 1 conserva la telemetría MAVLink2 parcial de RC10. Para la configuración heredada completa, pon **RENOVA_USB_V2=0**, guarda, cierra completamente Mission Planner y vuelve a abrirlo. Verifica la conexión y la lectura completa de parámetros. Repite posteriormente con valor 1 para evaluar el protocolo experimental.

No interpretes una opción moderna visible en Mission Planner como prueba de que el firmware la implementa. La calibración simple de acelerómetro y la calibración moderna de magnetómetro a bordo siguen fuera del alcance. Usa seis posiciones y calibración de brújula realizada desde la estación de tierra.

## 3. Registro de cada prueba

Guarda: identificación del ensayo, hora, SHA del HEX, configuración antes/después, procedimiento, resultado esperado, observación literal, aprobado/fallido/pendiente, archivo de evidencia y observador. Un ensayo no ejecutado queda **pendiente**, nunca aprobado ni cero fallos.

| ID | Procedimiento | Criterio y evidencia |
|---|---|---|
| H01 | 30 arranques desconectando toda alimentación; otros 30 reinicios con alimentación estable | Banner correcto, conexión y parámetros en cada intento. Registrar todos los tiempos/fallos; no extrapolar el 10/10 histórico de RC9 |
| H02 | Enumerar parámetros 3 veces en cada perfil. Guardar una modificación inocua conocida y restaurarla | Sin índices ausentes/duplicados; lectura igual al valor guardado tras apagar/encender. No usar parámetros de seguridad para probar escritura |
| H03 | Sesión USB de 30 min por perfil, con GPS y telemetría activa | Ningún reinicio no solicitado; conservar .tlog, fallos CRC, pausas y tasas. MEMINFO no equivale a una medición completa de pila |
| H04 | Placa nivelada sobre plano comprobado; ejecutar Level 10 veces | ACK correcto, roll/pitch y trim antes/después registrados; objetivo provisional ±1° respecto a referencia. Verificar persistencia |
| H05 | Repetir Level moviendo la placa y con inclinación >10° | Rechazo sin guardar trim nuevo. Guardar parámetros antes/después |
| H06 | Completar seis posiciones en orden: nivel, izquierda, derecha, nariz abajo, nariz arriba, invertida | Prompts correctos; avance una vez por confirmación; éxito solo al terminar. Registrar offsets/escalas/trim y prearm después de reiniciar |
| H07 | Iniciar seis posiciones y no confirmar una pose, manteniendo USB y alimentación | Fallo aproximadamente a los 30 s de esa espera; recuperación sin reiniciar; parámetros anteriores conservados. Cronometrar |
| H08 | Repetir H07 desconectando solo el enlace de datos, con fuente externa estable y sin potencia de motores | Misma recuperación al reconectar. Evitar confundir pérdida de comunicación con apagado de placa |
| H09 | Calibrar giroscopio inmóvil; comprobar brújula con referencias de orientación y movimiento lento | Resultado coherente con salud de sensor; offsets persistentes. La orientación gráfica del horizonte se interpreta junto con roll/pitch numéricos |
| H10 | Verificar presión/temperatura y deriva 15 min | Comparar presión local con instrumento de referencia; no presión meteorológica corregida al nivel del mar. En La Paz registrar altitud/condiciones reales |
| H11 | Medir tensión y corriente con instrumentos de referencia y carga de banco controlada | Valores, unidades, error absoluto/relativo y calibración de instrumentos. Confirmar capacidad y configuración del monitor |
| H12 | Radio: canales, extremos, centro, inversión, pérdida/restablecimiento del receptor | Configuración coherente y prearm activo; salida observada con actuadores aislados |
| H13 | Failsafes de radio, batería y GCS, más prearm y protección de bloqueo | Primero anotar parámetros y acciones esperadas del firmware. Aplicar fallos uno por uno con señales de salida observables y potencia aislada. No desactivar checks para forzar aprobado |
| H14 | DataFlash: escritura, lectura y descarga de log | Archivo válido, sin corrupción y con eventos esperados. Si el chip falla, registrar fallo; no declarar logging validado |
| H15 | Cámara, montura, sonar y geofence, si se dispone de equipo | Verificar cada función por separado. Equipo ausente = pendiente |
| H16 | Misiones y modos mediante perfil v1, desarmado | Carga/lectura coherente y rechazo de operaciones que requieran armado. Esto no valida navegación ni vuelo |
| H17 | Medir carga temporal y memoria en configuración representativa | Usar PM/DataFlash disponible y analizador lógico si se instrumenta una variante. Registrar instrumentación y hash diferente; no atribuir sus resultados automáticamente al HEX final |

Si una prueba necesita armado, verifica primero todas las condiciones reales que exige el firmware. Si no puede efectuarse de forma controlada con potencia de actuadores aislada, déjala pendiente. Los sensores desconectados no se prueban improvisando cortocircuitos en un bus alimentado.

El capturador se detiene si observa el vehículo armado. Las pruebas controladas de armado/failsafe usan un registro adecuado distinto; no elimines esa protección del capturador.

## 4. Captura reproducible de telemetría

Instala Python y las dependencias en tu PC:

```powershell
py -m pip install pymavlink==2.4.49 pyserial==3.5
py tools\bench_capture.py --port COM14 --baud 115200 --seconds 1800 --protocol 1 --out banco-RC11-v1 --hex APM-ReNova-rc11-Full-MS5607.hex --hardware "APM 2.8; MS5607 confirmado; GPS/modelo; receptor/modelo; fuente/tension"
```

Cierra Mission Planner antes de ejecutar el comando. Para otro ensayo usa una carpeta nueva. Repite con --protocol 2 y otro nombre si pruebas v2.

Se generan `telemetry.tlog`, `packets.jsonl`, `parameters.json`, `boot-times.json`, `summary.json` y hashes. Solo se envían heartbeat, solicitudes de lectura de parámetros y peticiones de telemetría. No se envían escrituras, calibraciones ni comandos de actuadores.

El hash indicado identifica el archivo que declaras haber cargado; el script no verifica por sí mismo la memoria Flash. Conserva aparte la verificación de avrdude. La separación entre paquetes observada en el PC no es la latencia del bucle AVR.

## 5. Criterio de cierre

Cualquier reset, pérdida persistente de parámetros, calibración aceptada incorrectamente, bloqueo o actuación inesperada mantiene el candidato bloqueado. Recupera el HEX previo con su configuración respaldada si es necesario y conserva los datos del fallo.

La siguiente revisión requiere los logs de carga, exportaciones antes/después, .tlog, resumen de pruebas y datos de instrumentos. No se publicará estable ni se declarará apto para vuelo basándose solo en compilación, simulador o capturas de pantalla.
