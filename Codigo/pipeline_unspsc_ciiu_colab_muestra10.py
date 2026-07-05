
# 📊 Pipeline completo de Limpieza y Asignación UNSPSC - CIIU (Muestra de 10 registros)

# ✅ Instalación de dependencias
!pip install -q pandas polars pyarrow sodapy nltk fuzzywuzzy rapidfuzz matplotlib seaborn scikit-learn openpyxl sentence-transformers

# ✅ Descarga de recursos de NLTK
import nltk
nltk.download('stopwords')
nltk.download('punkt')

# ✅ Configuración de entorno
from google.colab import drive
drive.mount('/content/drive')

import sys
sys.path.append('/content/drive/MyDrive/Colab Notebooks/202510_TESIS')

# ✅ Librerías
import polars as pl
import pandas as pd
import numpy as np
from sentence_transformers import SentenceTransformer
from sklearn.metrics.pairwise import cosine_similarity

# ✅ Carga del archivo .parquet
df = pl.read_parquet('/content/drive/MyDrive/Colab Notebooks/202510_TESIS/Datos/bronze/2024/S2.parquet')

# ✅ Tomar muestra aleatoria de 10 registros
df_muestra = df.sample(10)

# ✅ Crear columna combinada
df_muestra = df_muestra.with_columns(
    (df_muestra['descripcion_del_proceso'].fill_null('') + ". " + df_muestra['objeto_del_contrato'].fill_null('')).alias("descripcion_completa")
)

# ✅ Convertir a Pandas
descripciones = df_muestra['descripcion_completa'].to_pandas().astype(str).tolist()

# ✅ Códigos UNSPSC y CIIU de referencia
df_codigos = pd.DataFrame({
    "descripcion_contrato": [
        "Recolección de residuos hospitalarios",
        "Servicios de enfermería y atención médica",
        "Alquiler de infraestructura pública",
        "Servicios profesionales médicos",
        "Servicios técnicos en salud",
        "Servicios administrativos para hospitales",
        "Mantenimiento de equipos biomédicos",
        "Capacitación en manejo de desechos biológicos",
        "Suministro de material clínico",
        "Aseo y desinfección en centros de salud"
    ],
    "codigo_unspsc_sugerido": [
        "76121901 - Recolección de residuos médicos",
        "85101500 - Servicios de enfermería",
        "80131500 - Arrendamiento de propiedades",
        "85100000 - Servicios de salud",
        "85101700 - Servicios técnicos médicos",
        "93141500 - Servicios administrativos",
        "42294701 - Mantenimiento de equipo médico",
        "86101601 - Programas educativos de salud",
        "42172001 - Insumos médicos generales",
        "76121500 - Servicios de limpieza"
    ],
    "codigo_ciiu_sugerido": [
        "3812 - Recolección de desechos peligrosos",
        "8690 - Atención de la salud humana",
        "6820 - Actividades inmobiliarias realizadas con bienes propios o arrendados",
        "8621 - Actividades de la práctica médica",
        "8690 - Actividades de apoyo a la salud",
        "8412 - Regulación de servicios de salud",
        "3313 - Reparación de equipos electrónicos y ópticos",
        "8559 - Educación para adultos",
        "4649 - Comercio al por mayor de otros enseres",
        "8121 - Limpieza general de edificios"
    ]
})

# ✅ Generación de embeddings
model = SentenceTransformer('paraphrase-MiniLM-L6-v2')
embeddings_descripciones = model.encode(descripciones, show_progress_bar=True)
embeddings_ref = model.encode(df_codigos['descripcion_contrato'].tolist(), show_progress_bar=False)

# ✅ Cálculo de similitud
similaridades = cosine_similarity(embeddings_descripciones, embeddings_ref)
indices_maximos = np.argmax(similaridades, axis=1)
sim_max = np.max(similaridades, axis=1)

# ✅ Asignación basada en umbral
umbral = 0.50
df_muestra = df_muestra.to_pandas()

df_muestra['codigo_unspsc_estimado'] = [
    df_codigos.loc[i, 'codigo_unspsc_sugerido'] if s >= umbral else None
    for i, s in zip(indices_maximos, sim_max)
]

df_muestra['codigo_ciiu_estimado'] = [
    df_codigos.loc[i, 'codigo_ciiu_sugerido'] if s >= umbral else None
    for i, s in zip(indices_maximos, sim_max)
]

df_muestra['similitud_maxima'] = sim_max

# ✅ Visualización de resultados
df_muestra[['descripcion_completa', 'codigo_unspsc_estimado', 'codigo_ciiu_estimado', 'similitud_maxima']]
