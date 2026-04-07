# 🧠 Catálogo de Imágenes MRI — BrainWeb Simulated Brain Database (SBD)

> Este documento describe la estructura completa de la base de datos de imágenes de resonancia magnética descargadas de [BrainWeb](https://brainweb.bic.mni.mcgill.ca/), incluyendo qué contiene cada carpeta, qué representa cada tipo de imagen y cómo varían entre sí.

---

## 📁 Estructura general de carpetas

```
DataBase/data/raw/
├── 🟢 normal/                ← Cerebro sano (sin patología)
│   ├── T1/                   ← 18 volúmenes T1-weighted
│   │   ├── normal_t1_pn0_rf0.mnc.gz
│   │   ├── normal_t1_pn0_rf20.mnc.gz
│   │   ├── normal_t1_pn0_rf40.mnc.gz
│   │   ├── normal_t1_pn1_rf0.mnc.gz
│   │   ├── ...               (6 niveles de ruido × 3 niveles RF = 18 archivos)
│   │   └── normal_t1_pn9_rf40.mnc.gz
│   ├── T2/                   ← 18 volúmenes T2-weighted
│   │   └── ...
│   └── PD/                   ← 18 volúmenes Proton Density
│       └── ...
│
└── 🔴 ms/                    ← Cerebro con lesiones de Esclerosis Múltiple
    ├── T1/                   ← 18 volúmenes T1-weighted
    │   ├── ms_t1_pn0_rf0.mnc.gz
    │   ├── ...
    │   └── ms_t1_pn9_rf40.mnc.gz
    ├── T2/                   ← 18 volúmenes T2-weighted
    │   └── ...
    └── PD/                   ← 18 volúmenes Proton Density
        └── ...
```

> 📊 **Total: 108 volúmenes** (2 clases × 3 modalidades × 6 ruidos × 3 RF = 108)

![Estructura de carpetas](estructura_carpetas.png)

---

## 📦 Qué contiene cada archivo

Cada archivo `.mnc.gz` es un **volumen 3D completo del cerebro** comprimido con gzip en formato MINC (Medical Imaging NetCDF).

| Propiedad | Valor |
|---|---|
| 💾 Formato | MINC 1 (`.mnc`), comprimido con gzip (`.mnc.gz`) |
| 📐 Dimensiones | 181 × 217 × 181 voxels |
| 📏 Tamaño de voxel | 1mm × 1mm × 1mm (isotrópico) |
| 🔢 Total de voxels | ~7.1 millones por volumen |
| 🔣 Tipo de dato | signed short (16 bits) |
| 📁 Tamaño comprimido | 8–11 MB por archivo |
| 📂 Tamaño descomprimido | 13.6 MB por archivo |

Cada volumen puede visualizarse en **tres planos ortogonales**:
- 🔵 **Axial**: corte horizontal (vista desde arriba)
- 🟢 **Coronal**: corte frontal (vista de frente)
- 🟠 **Sagital**: corte lateral (vista de lado)

---

## 🧑‍⚕️ Clases de sujeto

### 🟢 `normal/` — Cerebro sano

Simulación basada en un modelo anatómico de cerebro normal sin patologías. Sirve como **ground truth** (referencia) para evaluar algoritmos de procesamiento de imágenes.

### 🔴 `ms/` — Cerebro con Esclerosis Múltiple

Simulación basada en un modelo anatómico de cerebro con **lesiones de esclerosis múltiple (MS)**. Las lesiones aparecen como áreas donde la señal difiere del cerebro normal, especialmente visibles en T2 y PD como zonas hiperintensas (más brillantes).

### 🔍 Comparación visual: Normal vs MS

![Comparación Normal vs MS](comparacion_normal_vs_ms.png)

> La fila superior muestra el cerebro normal y la inferior el cerebro con MS, en las tres modalidades. Las diferencias son sutiles a simple vista, pero medibles cuantitativamente.

### 🗺️ Mapa de diferencias (MS - Normal)

![Mapa de diferencias](diferencia_normal_vs_ms.png)

> La fila inferior muestra en **🔴 rojo** las zonas donde MS tiene mayor intensidad que normal (lesiones) y en **🔵 azul** donde tiene menor intensidad. Las zonas coloreadas revelan la ubicación exacta de las lesiones de esclerosis múltiple.

---

## 🔬 Modalidades de adquisición (subcarpetas T1, T2, PD)

Cada modalidad simula una secuencia de pulso diferente del equipo de resonancia magnética. Todas capturan la misma anatomía del cerebro pero con **contrastes distintos** entre tejidos.

### ⬜ `T1/` — T1-weighted (ponderada en T1)

- **Contraste**: Materia blanca brillante, materia gris intermedia, líquido cefalorraquídeo (LCR) oscuro
- **Uso principal**: Visualización de anatomía estructural del cerebro
- **Rango de valores**: 0 – 1,197 (normal), 0 – 1,582 (MS)

![Normal T1 — 3 planos](normal_t1_3planos.png)
![MS T1 — 3 planos](ms_t1_3planos.png)

### ⬛ `T2/` — T2-weighted (ponderada en T2)

- **Contraste**: Invertido respecto a T1. LCR brillante, materia blanca más oscura
- **Uso principal**: Detección de lesiones y patologías (las lesiones MS se ven hiperintensas/brillantes)
- **Rango de valores**: 0 – 4,742 (normal), 0 – 5,121 (MS)

![Normal T2 — 3 planos](normal_t2_3planos.png)
![MS T2 — 3 planos](ms_t2_3planos.png)

### 🔘 `PD/` — Proton Density (densidad de protones)

- **Contraste**: Señal proporcional a la densidad de protones del tejido. Contraste suave entre tejidos
- **Uso principal**: Complementa T1 y T2 para diferenciar tipos de tejido
- **Rango de valores**: 0 – 6,136 (normal), 0 – 6,210 (MS)

![Normal PD — 3 planos](normal_pd_3planos.png)
![MS PD — 3 planos](ms_pd_3planos.png)

---

## ⚙️ Parámetros de simulación (variantes por archivo)

Cada nombre de archivo codifica sus parámetros:

```
{clase}_{modalidad}_pn{ruido}_rf{inhomogeneidad}.mnc.gz
```

### 📶 Ruido (`pn`) — 6 niveles

Simula el ruido inherente al proceso de adquisición de MRI (ruido térmico/electrónico). El porcentaje se calcula relativo al tejido más brillante.

| Nivel | Descripción |
|---|---|
| `pn0` | ✨ Sin ruido — imagen perfecta (ground truth ideal) |
| `pn1` | 🔹 1% de ruido — apenas perceptible |
| `pn3` | 🔸 3% de ruido — leve granularidad |
| `pn5` | 🟡 5% de ruido — ruido moderado, visible |
| `pn7` | 🟠 7% de ruido — ruido notable |
| `pn9` | 🔴 9% de ruido — ruido severo, degrada detalles finos |

### 📡 Inhomogeneidad RF (`rf`) — 3 niveles

Simula artefactos de **no-uniformidad del campo magnético** del equipo MRI. Causa que una misma estructura anatómica tenga diferente intensidad según su posición en la imagen.

| Nivel | Descripción |
|---|---|
| `rf0` | ✨ Sin artefacto — campo magnético uniforme |
| `rf20` | 🟡 20% de inhomogeneidad — variación suave de brillo |
| `rf40` | 🔴 40% de inhomogeneidad — variación marcada de brillo |

### 🔢 Grilla completa: Ruido × RF

Cada subcarpeta contiene las **18 combinaciones** posibles (6 ruidos × 3 RF):

**🟢 Normal T1 — todas las combinaciones:**

![Grilla ruido×RF Normal T1](grilla_ruido_rf_normal_t1.png)

> ➡️ Columnas: nivel de ruido creciente (izquierda limpio, derecha ruidoso)
> ⬇️ Filas: nivel de inhomogeneidad RF creciente (arriba uniforme, abajo no-uniforme)

**🔴 MS T2 — todas las combinaciones (donde las lesiones son más visibles):**

![Grilla ruido×RF MS T2](grilla_ruido_rf_ms_t2.png)

---

## 🏷️ Convención de nombres

```
{clase}_{modalidad}_pn{ruido}_rf{inhomogeneidad}.mnc.gz
```

| Archivo | Clase | Modalidad | Ruido | RF |
|---|---|---|---|---|
| `normal_t1_pn0_rf0.mnc.gz` | 🟢 Cerebro sano | T1-weighted | 0% (limpio) | 0% (uniforme) |
| `normal_t2_pn5_rf20.mnc.gz` | 🟢 Cerebro sano | T2-weighted | 5% | 20% |
| `ms_pd_pn9_rf40.mnc.gz` | 🔴 Esclerosis múltiple | Proton Density | 9% (muy ruidoso) | 40% (muy no-uniforme) |

---

## 📊 Resumen cuantitativo

| Clase | Modalidad | Archivos | Tamaño total (aprox.) |
|---|---|---|---|
| 🟢 normal | T1 | 18 | ~180 MB |
| 🟢 normal | T2 | 18 | ~190 MB |
| 🟢 normal | PD | 18 | ~185 MB |
| 🔴 ms | T1 | 18 | ~182 MB |
| 🔴 ms | T2 | 18 | ~192 MB |
| 🔴 ms | PD | 18 | ~187 MB |
| **📦 Total** | | **108** | **~1.1 GB** |

---

## 🔗 Fuente de datos

| | Detalle |
|---|---|
| 🌐 **Origen** | [BrainWeb: Simulated Brain Database](https://brainweb.bic.mni.mcgill.ca/) |
| 🟢 **Normal** | Endpoint `/cgi/brainweb1` — modelo anatómico ICBM normal |
| 🔴 **MS** | Endpoint `/cgi/brainweb2` — modelo anatómico AI msles2 (MS lesions) |
| 🔧 **Script** | `DataBase/scripts/download_sbd.py` |
| ⚙️ **Config** | `DataBase/config/download_config.json` |
