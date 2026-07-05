#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
Aporte empirico sobre los catalogos reales UNSPSC/CIIU de este proyecto.

Reutiliza los *outputs* del pipeline de la tesis (embeddings SBERT y catalogos de
referencia; NO re-ejecuta los notebooks) y calcula dos cosas:

  (A) Desajuste geometria-jerarquia: correlacion de Spearman entre la distancia
      coseno de los embeddings y la distancia jerarquica de arbol (por prefijo de
      codigo), dentro de cada catalogo. Cuantifica que los embeddings euclidianos
      codifican debilmente la jerarquia -> motiva geometria hiperbolica y
      alineacion estructural.

  (C) Alineacion Fused Gromov-Wasserstein (FGW) CIIU <-> UNSPSC (agregado por
      familia), con la distancia de ARBOL como costo estructural y la distancia
      coseno como costo semantico. Barre alpha y expone el trade-off
      semantico<->estructural, un grado de libertad ausente en el mapeo por coseno.

Requiere: numpy, pandas, pyarrow, scikit-learn, scipy, POT (pip install POT).
Insumos (generados por los notebooks de Codigo/, NO versionados por tamano):
  Modelos/ciiu_df_referencia.parquet, Modelos/unspsc_df_referencia.parquet,
  Datos/cache/embeddings_ciiu_cosine.npy, Datos/cache/embeddings_unspsc_cosine.npy
Salidas: analisis/resultados_aporte.json y analisis/figuras/*.pdf

NOTA DE HONESTIDAD: es una prueba de concepto. La agregacion por familia (embedding
medio) es tosca, el analisis usa geometria euclidiana (no aun la hiperbolica) y NO
hay patron de correspondencia UNSPSC-CIIU externo, de modo que NO se afirma que un
metodo "gane" a otro: se diagnostican brechas y se demuestra que el metodo corre.
"""
import os, json, warnings
import numpy as np, pandas as pd
from sklearn.metrics.pairwise import cosine_similarity
from scipy.stats import spearmanr
import ot
warnings.filterwarnings("ignore")
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
FIG = os.path.join(HERE, "figuras"); os.makedirs(FIG, exist_ok=True)
rng = np.random.default_rng(0)

ciiu = pd.read_parquet(os.path.join(ROOT, "Modelos", "ciiu_df_referencia.parquet")).reset_index(drop=True)
unspsc = pd.read_parquet(os.path.join(ROOT, "Modelos", "unspsc_df_referencia.parquet")).reset_index(drop=True)
Ec = np.load(os.path.join(ROOT, "Datos", "cache", "embeddings_ciiu_cosine.npy")).astype(np.float64)
Eu = np.load(os.path.join(ROOT, "Datos", "cache", "embeddings_unspsc_cosine.npy")).astype(np.float64)
Ec /= np.linalg.norm(Ec, axis=1, keepdims=True); Eu /= np.linalg.norm(Eu, axis=1, keepdims=True)
ciiu["codigo"] = ciiu["codigo"].astype(str)
unspsc["codigo"] = unspsc["codigo"].astype(str).str.zfill(8)


def tree_dist(codes):
    """Distancia jerarquica por prefijo: d(a,b) = (|a|-k) + (|b|-k), k = prefijo comun."""
    n = len(codes); D = np.zeros((n, n))
    for i in range(n):
        a = codes[i]
        for j in range(i + 1, n):
            b = codes[j]; k = 0
            for x, y in zip(a, b):
                if x == y: k += 1
                else: break
            D[i, j] = D[j, i] = (len(a) - k) + (len(b) - k)
    return D


def cos_dist(X): return 1.0 - cosine_similarity(X)


# ---------- (A) desajuste embedding <-> jerarquia ----------
def mismatch(codes, E, sample=None):
    if sample and len(codes) > sample:
        idx = rng.choice(len(codes), sample, replace=False)
        codes = [codes[i] for i in idx]; E = E[idx]
    T = tree_dist(codes); C = cos_dist(E); iu = np.triu_indices(len(codes), 1)
    return float(spearmanr(C[iu], T[iu]).correlation), len(codes)

rho_c, nc = mismatch(list(ciiu["codigo"]), Ec)
rho_u, nu = mismatch(list(unspsc["codigo"]), Eu, sample=2500)
print(f"(A) Spearman(cos, arbol)  CIIU={rho_c:.3f} (n={nc})  UNSPSC={rho_u:.3f} (n={nu})")

# ---------- (C) FGW con estructura de arbol, barrido de alpha ----------
unspsc["fam"] = unspsc["codigo"].str[:4]
fams = sorted(unspsc["fam"].unique())
idxf = {f: unspsc.index[unspsc["fam"] == f].to_numpy() for f in fams}
Gu = np.vstack([Eu[idxf[f]].mean(0) for f in fams]); Gu /= np.linalg.norm(Gu, axis=1, keepdims=True)
famsize = np.array([len(idxf[f]) for f in fams], float)
print(f"(C) UNSPSC agregado a {len(fams)} familias")

C1 = tree_dist(list(ciiu["codigo"])); C1 /= C1.max()
C2 = tree_dist(fams); C2 /= C2.max()
M = 1.0 - cosine_similarity(Ec, Gu); M /= M.max()
p = np.ones(len(Ec)) / len(Ec); q = famsize / famsize.sum()

iu = np.triu_indices(len(Ec), 1); c1v = C1[iu]
def struct_pres(j): return float(spearmanr(c1v, C2[j[iu[0]], j[iu[1]]]).correlation)

alphas = [0.0, 0.1, 0.25, 0.5, 0.75, 0.9]; curve = []; j0 = None
for a in alphas:
    T = ot.gromov.fused_gromov_wasserstein(M, C1, C2, p, q, loss_fun="square_loss", alpha=a, symmetric=True, max_iter=200)
    j = T.argmax(1)
    if a == 0.0: j0 = j
    curve.append({"alpha": a, "costo_semantico": float(M[np.arange(len(Ec)), j].mean()),
                  "preservacion_estructura": struct_pres(j), "acuerdo_vs_alpha0": float((j == j0).mean())})
    print(f"   alpha={a:>4}: sem={curve[-1]['costo_semantico']:.3f}  "
          f"estruct={curve[-1]['preservacion_estructura']:.3f}  acuerdo={curve[-1]['acuerdo_vs_alpha0']:.3f}")

json.dump({"A_desajuste": {"spearman_ciiu": rho_c, "n_ciiu": nc, "spearman_unspsc": rho_u, "n_unspsc": nu},
           "C_fgw": {"n_ciiu": int(len(Ec)), "n_familias": int(len(fams)), "curva": curve}},
          open(os.path.join(HERE, "resultados_aporte.json"), "w"), ensure_ascii=False, indent=2)

# ---------- figuras ----------
plt.rcParams.update({"font.size": 10})
T = tree_dist(list(ciiu["codigo"])); C = cos_dist(Ec); iu2 = np.triu_indices(len(ciiu), 1)
sel = rng.choice(len(iu2[0]), min(6000, len(iu2[0])), replace=False)
fig, ax = plt.subplots(figsize=(4.2, 3.0))
ax.scatter(T[iu2][sel] + rng.uniform(-0.15, 0.15, len(sel)), C[iu2][sel], s=3, alpha=0.15, color="#2b6ca3", rasterized=True)
for d in sorted(set(T[iu2])): ax.plot(d, np.median(C[iu2][T[iu2] == d]), "D", color="#b0442b", ms=6)
ax.set_xlabel("distancia jerarquica (arbol CIIU)"); ax.set_ylabel("distancia coseno (embeddings)")
ax.set_title(f"Desajuste geometria-jerarquia (CIIU)  rho={rho_c:.2f}")
fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_desajuste_jerarquia.pdf"), dpi=150); plt.close(fig)

A = [c["alpha"] for c in curve]; S = [c["costo_semantico"] for c in curve]; E = [c["preservacion_estructura"] for c in curve]
fig, ax = plt.subplots(figsize=(4.4, 3.0)); ax2 = ax.twinx()
l1, = ax.plot(A, S, "o-", color="#b0442b", label="costo semantico")
l2, = ax2.plot(A, E, "s-", color="#2b7a4b", label="preservacion estructura")
ax.set_xlabel("alpha (0 = coseno; 1 = solo estructura)"); ax.set_ylabel("costo semantico", color="#b0442b")
ax2.set_ylabel("rho estructura", color="#2b7a4b"); ax.set_title("Trade-off semantico-estructural del FGW")
ax.legend(handles=[l1, l2], loc="center right", fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(FIG, "fig_fgw_tradeoff.pdf")); plt.close(fig)
print("Listo: analisis/resultados_aporte.json y analisis/figuras/*.pdf")
