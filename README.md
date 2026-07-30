# Inventario de emisiones atmosféricas por fuentes de área — estaciones de servicio

Estimación de emisiones de **Compuestos Orgánicos Volátiles (COV / VOC)** provenientes del
**almacenamiento y distribución de combustibles líquidos** (gasolina) en estaciones de
servicio del Valle de Aburrá, tratadas como **fuentes de área / dispersas**.

Proyecto de demostración de la metodología de construcción, validación y estimación de un
inventario de emisiones, aplicando **factores de emisión de la US EPA AP-42, Cap. 5.2**
("Transportation and Marketing of Petroleum Liquids").

## Metodología

1. **Datos de actividad.** Inventario de 128 estaciones (EDS) con ventas mensuales de
   gasolina distribuidas por municipio del Valle de Aburrá.
2. **Control de calidad.** Verificación de duplicados, valores no positivos y detección de
   outliers por rango intercuartil (IQR).
3. **Estimación de emisiones.** Aplicación de factores AP-42 por proceso: llenado de tanque
   subterráneo (carga sumergida), respiración/vaciado del tanque, desplazamiento de vapor en
   el repostaje y derrames.
4. **Escenarios de control.** Recuperación de vapores Fase I y Fase II.
5. **Incertidumbre.** Simulación Monte Carlo (n = 5.000) propagando 20 % de incertidumbre por
   factor de emisión → intervalo de confianza del 90 %.
6. **Agregación** espacial (por municipio y georreferenciada) y perfil temporal mensual.

## Factores de emisión (AP-42, gasolina) [lb VOC / 1000 gal]

| Proceso | Factor (sin control) |
|---|---|
| Llenado de tanque subterráneo (sumergido) | 7.3 |
| Respiración / vaciado del tanque | 1.0 |
| Repostaje — desplazamiento de vapor | 11.0 |
| Derrames | 0.7 |
| **Total** | **20.0** |

## Resultados (dataset de ejemplo)

- Gasolina despachada: **≈ 99.7 millones gal/año**
- VOC total (sin control): **≈ 904 t/año**
- VOC total con recuperación de vapores (I + II): **≈ 90 t/año (−90 %)**
- Intervalo 90 % (Monte Carlo): **[712 ; 1.101] t/año**
- Mayores aportes: Medellín, Itagüí, Envigado

## Ejecutar

```bash
pip install numpy pandas matplotlib
python estimacion_emisiones.py
```

Genera `emisiones_estaciones.csv` y las figuras en `figs/`.

## Archivos

- `estimacion_emisiones.py` — script de estimación, validación e incertidumbre
- `emisiones_estaciones.csv` — inventario por estación (salida)
- `figs/` — figuras generadas
- `index.html` — reporte web (GitHub Pages)

> Los volúmenes por estación son sintéticos pero de orden de magnitud realista; los factores
> de emisión son valores publicados AP-42. El fin es demostrar la metodología, no reportar
> cifras oficiales.
