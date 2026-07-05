# Alineación de taxonomías UNSPSC–CIIU en la contratación pública

Código para la clasificación y alineación semántica entre dos sistemas de codificación de la contratación
pública colombiana:

- **UNSPSC** — *qué se compra* (bienes y servicios, ~49 000 códigos jerárquicos).
- **CIIU / ISIC** — *quién lo vende* (actividad económica del proveedor, ~500 códigos).

El sistema base construye representaciones semánticas de las descripciones contractuales con **Sentence-BERT**
e indexa los catálogos con **FAISS** para recuperar, por similitud coseno, los códigos más afines a cada
descripción. Este repositorio contiene el **código** (descarga y limpieza de datos de SECOP, construcción de
índices, clasificación y evaluación) y un ejercicio de análisis que fortalece el enfoque.

> Los datos y modelos pesados (embeddings `.npy`, índices `.faiss`, parquets crudos de SECOP; ~1 GB) **no se
> versionan** (ver `.gitignore`). Se regeneran con los cuadernos de `Codigo/`.

## Estructura

```
.
├── Codigo/            # Cuadernos: descarga/limpieza SECOP, cargue UNSPSC/CIIU, EDA, clasificación
├── app/utils/         # Utilidades de limpieza, indexado y gestión de vistas
├── analisis/          # Ejercicio empírico sobre los catálogos reales (ver analisis/README.md)
│   ├── compute_aporte.py
│   ├── resultados_aporte.json
│   └── figuras/
├── Documentacion/
├── pyproject.toml · requeriments.txt
└── (Datos/ y Modelos/ — no versionados)
```

## Ejercicio de análisis (`analisis/`)

Sobre los catálogos y *embeddings* reales del proyecto se calculan dos resultados que motivan y demuestran una
línea de fortalecimiento (transporte óptimo + geometría de la jerarquía):

1. **Los *embeddings* euclidianos codifican débilmente la jerarquía** — la correlación de Spearman entre la
   distancia coseno y la distancia de árbol es de solo **ρ = 0.10 (CIIU)** y **0.32 (UNSPSC)**.
2. **Alineación Fused Gromov–Wasserstein (FGW)** — al usar la distancia de árbol como costo estructural, el
   acoplamiento recupera coherencia jerárquica de forma controlada por α (de **ρ ≈ 0.07 a 0.43**) a bajo costo
   semántico, un grado de libertad que el mapeo por coseno no ofrece.

Detalle, alcance honesto y modo de ejecución en [`analisis/README.md`](analisis/README.md).

## Reproducir

```bash
pip install -r requeriments.txt      # o: poetry install
# El ejercicio de analisis/ requiere ademas: pip install POT
python analisis/compute_aporte.py    # usa Modelos/ y Datos/cache/ (regenerados por Codigo/)
```

## Licencia

Ver [`LICENSE`](LICENSE).
