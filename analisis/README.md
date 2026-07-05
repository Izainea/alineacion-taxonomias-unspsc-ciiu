# Ejercicio empírico: geometría e hiperbolicidad de la alineación UNSPSC–CIIU

`compute_aporte.py` reutiliza los *outputs* del pipeline de la tesis (los *embeddings* SBERT y los catálogos
de referencia; **no** re-ejecuta los cuadernos) y calcula dos cosas sobre los **502 códigos CIIU** y los
**49 022 UNSPSC** reales.

## (A) Desajuste geometría–jerarquía

Correlación de Spearman entre la **distancia coseno** de los *embeddings* y la **distancia jerárquica de
árbol** (por prefijo de código), dentro de cada catálogo:

| Catálogo | ρ(coseno, árbol) | n |
|---|---|---|
| CIIU   | **0.10** | 502 |
| UNSPSC | **0.32** | 2500 (muestra) |

La geometría euclidiana del *embedding* apenas refleja la jerarquía → argumento empírico para representar las
taxonomías en un espacio que sí la codifique (hiperbólico) y para alinear usando la estructura (FGW).

## (C) Alineación FGW: trade-off semántico–estructural

Acoplamiento **Fused Gromov–Wasserstein** entre CIIU y UNSPSC (agregado a 420 familias), con la distancia de
árbol como costo estructural y la coseno como costo semántico, barriendo α:

| α | Costo semántico | Preservación estructura ρ | Acuerdo vs. α=0 |
|---|---|---|---|
| 0.00 | 0.468 | 0.07 | 1.00 |
| 0.25 | 0.467 | 0.11 | 0.88 |
| 0.50 | 0.472 | 0.20 | 0.62 |
| 0.75 | 0.489 | 0.35 | 0.38 |
| 0.90 | 0.507 | 0.43 | 0.24 |

En α=0 el acoplamiento coincide con el mapeo por coseno y su preservación de estructura es nula (ρ≈0.07); al
activar el término estructural la preservación se **casi triplica** (ρ≈0.20 con α=0.5) por un costo semántico
apenas mayor (+0.9 %), y llega a 0.43.

## Alcance (honesto)

Es una **prueba de concepto**: la agregación por familia con *embedding* medio es tosca, el análisis usa
geometría euclidiana (no aún la hiperbólica) y **no hay patrón de correspondencia UNSPSC–CIIU externo**, de
modo que **no se afirma que un método "gane" a otro**. Lo que la evidencia establece es (i) que los
*embeddings* actuales no capturan la jerarquía y (ii) que el FGW recupera coherencia estructural de forma
controlada sobre los catálogos reales.

## Ejecutar

```bash
pip install numpy pandas pyarrow scikit-learn scipy matplotlib POT
python compute_aporte.py     # desde la raíz: python analisis/compute_aporte.py
```

Insumos requeridos (regenerados por los cuadernos de `Codigo/`, no versionados):
`Modelos/ciiu_df_referencia.parquet`, `Modelos/unspsc_df_referencia.parquet`,
`Datos/cache/embeddings_ciiu_cosine.npy`, `Datos/cache/embeddings_unspsc_cosine.npy`.
Salidas: `resultados_aporte.json` y `figuras/*.pdf`.
