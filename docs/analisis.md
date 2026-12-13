# Diagnóstico — TT-API (analizador de sentimiento con K-means)

> **Nota de reordenamiento (2026-12-13):** este diagnóstico describe la
> estructura *anterior* al reordenamiento de carpetas: un único app Django
> llamado `ttapi/` que mezclaba configuración (`settings.py`, `urls.py`,
> `asgi.py`, `wsgi.py`), autenticación/usuario, el dominio de análisis de
> sentimiento (`models.py`, `views.py`, `kmeans.py`, `lexicon.py`) y datos
> sueltos (`Frases.txt`, `LexiconSimple.csv`), todo en el mismo directorio.
> Las rutas de archivo citadas abajo (`ttapi/...`) son las de ese momento;
> tras el reordenamiento ahora viven en `config/`, `accounts/` y
> `analysis/` (con `analysis/engines/` y `analysis/data/`). El diagnóstico
> en sí sigue siendo válido, solo cambiaron las rutas.

> Fase 1 del plan acordado. Todo lo descrito aquí fue comprobado corriendo el
> código (servidor Django real, peticiones HTTP reales) salvo que se indique
> expresamente como "supuesto" o "no verificado". No se modificó ningún
> archivo del proyecto para este diagnóstico (se usó un venv temporal fuera
> del repo, ya eliminado).

## 1. Qué se quería lograr

No hay README ni documento de reporte en el repo, así que el objetivo se
infiere del código: una API REST (Django + DRF) donde un usuario autenticado
por JWT puede enviar texto y recibir un análisis de sentimiento/emoción en
6 dimensiones (Alegría, Tristeza, Ira, Sorpresa, Miedo, Disgusto), usando
K-means para agrupar frases por similitud emocional, y guardar esos análisis
asociados a su cuenta. *(Supuesto, inferido del código — no hay documento
fuente que lo confirme.)*

## 2. Arquitectura y stack *(comprobado)*

- Django 5.1 + Django REST Framework, autenticación JWT
  (`djangorestframework-simplejwt`), CORS abierto (`django-cors-headers`).
- Base de datos: MySQL remoto, un único host hardcodeado en
  `ttapi/settings.py:68-77` (ver §5, seguridad).
- Un solo app Django (`ttapi`), sin separación entre API y motor de
  análisis: todo vive en `ttapi/views.py`, `ttapi/kmeans.py`,
  `ttapi/lexicon.py`.
- Tres implementaciones distintas y redundantes del mismo problema:
  - `ttapi/kmeans.py` → `kmeans_custom`: K-means genérico sobre vectores
    numpy, es el que usa la API real (`views.py:16`).
  - `ttapi/lexicon.py`: diccionario Python de 536 palabras → vector de
    6 pesos. Es el lexicon que usa la API real.
  - `ttapi/kmeans-copia.py` y `ttapi/kmeanssimple.py`: dos variantes CLI
    standalone, basadas en otro lexicon distinto (`LexiconSimple.csv`),
    con su propia tokenización y normalización de acentos. **No se usan
    desde la API** (no hay ningún `import` de ellos en `views.py` ni
    `urls.py`) — son prototipos/experimentos previos, código muerto en
    producción.
- No hay carpeta `migrations/` en `ttapi/` → el modelo `Analisis` nunca
  tuvo una migración generada; la tabla en la BD remota, si existe, no fue
  creada por Django migrations (o se creó a mano / con `migrate` fuera del
  repo, sin dejar rastro versionado).
- No existe `requirements.txt`, `pyproject.toml` ni ningún archivo de
  dependencias. `package-lock.json` en la raíz es un archivo npm vacío
  (`packages: {}`) — no corresponde a ningún `package.json` ni frontend
  real; es basura sin uso.

## 3. Qué sí funciona *(comprobado)*

Se instalaron las dependencias (Django, djangorestframework,
djangorestframework-simplejwt, django-cors-headers, numpy, mysqlclient) en
un venv temporal y se corrió `manage.py check` y `manage.py runserver`.

- El endpoint público `POST /emotions/analasis/`
  (`ClusterSentimentAnalysisView`, `ttapi/views.py:26-134`) **funciona de
  extremo a extremo sin base de datos**: recibe una lista de textos, vectoriza
  cada palabra contra `lexicon.py`, corre `kmeans_custom` probando k=1..7 y
  elige k por el método del codo, y devuelve clusters con centroides y la
  frase asignada a cada uno. Probado con peticiones reales, responde 200 con
  JSON coherente.
- El endpoint `POST /emotions/simulate/` (`EmotionSimulationView`) funciona:
  devuelve valores aleatorios, no hace análisis real (es un mock declarado
  como tal en el propio nombre de la ruta).
- `GET /me/analsis` responde 401 correctamente si no hay token — el
  middleware de autenticación JWT está bien conectado a nivel de ruteo.
- Las rutas de registro/login/usuario (`register/`, `login/`, `user/...`)
  no se probaron de extremo a extremo porque requieren la base de datos
  MySQL remota (credenciales reales en el repo, ver §5); por diseño de la
  Fase 1 no se intentó conectar a esa base de datos de terceros sin tu
  autorización explícita. *(No verificado.)*

## 4. Qué falló / qué faltó, por categoría

### 4.1 Datos (lexicon)

- `ttapi/lexicon.py` es un diccionario de 536 entradas, **sin acentos
  normalizados**: la clave es `"alegría"` (con tilde) pero
  `ClusterSentimentAnalysisView.obtener_sentimiento` (`views.py:29-36`)
  busca la palabra tal como viene del texto, en minúsculas, sin quitar
  tildes. **Comprobado**: con el texto `"que alegria tan bonita"` (sin
  tilde) la palabra no matchea ninguna entrada del lexicon y se ignora por
  completo — el texto puede quedar sin ningún sentimiento detectado y ser
  descartado de la respuesta (`views.py:76-77`, `if np.any(vector_emocional)`).
  Las dos variantes standalone (`kmeans-copia.py`, `kmeanssimple.py`) sí
  tienen una función `normalizar()` que quita tildes con
  `unicodedata.normalize('NFD', ...)` — ese fix existe en el código, pero
  nunca se aplicó a la ruta que usa la API real.
- El lexicon de producción no tiene ninguna fuente citada (no es un léxico
  estándar como NRC o SEL), los valores parecen asignados a mano/heurística
  y no hay forma de auditar su calidad.
- No hay ningún dataset etiquetado de referencia en el repo (ni en
  `Frases.txt`, que es solo una lista de frases sin etiqueta de sentimiento)
  para medir si el sistema clasifica bien. Esto hace imposible evaluar el
  modelo objetivamente tal como está.

### 4.2 Preprocesamiento

- Tokenización mínima: `texto.lower().split()` (`views.py:72`), sin quitar
  puntuación, sin stopwords, sin normalizar acentos — a diferencia de
  `lexicon.py` (el módulo standalone, no el dict) que sí tokeniza con
  stopwords y normalización. La API real usa el preprocesamiento más débil
  de los tres que existen en el repo.
- Sin ese preprocesamiento, cualquier signo de puntuación pegado a una
  palabra (`"feliz."`, `"¡triste!"`) hace que no matchee el lexicon.
  *(Comprobado por lectura de código; no se probó cada caso borde
  exhaustivamente.)*

### 4.3 Modelo (K-means) — el problema central, "nunca quedó bien"

- **No determinismo comprobado**: `kmeans_custom` (`ttapi/kmeans.py:28`)
  inicializa centroides con `np.random.choice` sin semilla fija. Se mandó
  la *misma* petición HTTP tres veces seguidas con las mismas 3-5 frases:
  el número de clusters elegido y la asignación de cada frase a
  "Cluster 1" vs "Cluster 2" **cambió entre ejecuciones** (verificado con
  curl, ver transcripción de la sesión). Esto significa que la misma frase
  puede caer en un cluster distinto en cada llamada — el sistema no es
  reproducible ni estable, lo cual invalida cualquier intento de usarlo como
  clasificador consistente.
- **El número de clusters se recalcula en cada petición** llamando a
  `kmeans_custom` hasta 7 veces (`encontrar_k_optimo`, `views.py:38-55`)
  solo para elegir k vía "codo" de la inercia — con el agravante de que cada
  una de esas 7 corridas también es no determinista. Es costoso y además la
  heurística del codo con pocos puntos (3-5 frases, como espera un request
  típico) es estadísticamente poco confiable.
- **Los clusters no tienen una etiqueta de sentimiento real**: la respuesta
  nombra los grupos como `"Cluster 1"`, `"Cluster 2"`, etc. (`views.py:118`),
  no como "Alegría" o "Tristeza". El cliente tendría que inferir el
  sentimiento dominante leyendo los 6 valores del centroide — no hay mapeo
  automático cluster → etiqueta. Esto es consistente con la queja de que
  "nunca quedó bien": K-means no supervisado agrupa por similitud, pero el
  problema real (sentimiento dominante de una frase) es de clasificación,
  no de clustering puro, y el código no cierra ese círculo.
- `kmeans_custom` no maneja clusters vacíos: si `data[labels == j]` queda
  vacío, `.mean(axis=0)` devuelve `nan` y el centroide correspondiente se
  vuelve `NaN` — el código de `views.py:106-112` sí blinda esto reemplazando
  `NaN` por `0` en la respuesta, pero la convergencia (`np.linalg.norm`,
  `kmeans.py:41`) con un centroide `NaN` puede comportarse de forma errática
  en iteraciones siguientes. *(Razonado por lectura de código, no
  reproducido con un caso forzado.)*

### 4.4 Evaluación

- No existe ningún script, test ni métrica (accuracy, F1, matriz de
  confusión) en el repo. No hay forma de saber, con datos, si el sistema
  mejoró o empeoró entre versiones. El historial de commits
  (`e00e7ab Implementacion de Kmeans`, `efdadbe Ajuste a kameans y lexicon`)
  sugiere ajustes manuales/heurísticos sin medición formal.

### 4.5 Código (bugs y deuda técnica, aparte del modelo)

Todo lo siguiente fue **comprobado** corriendo el servidor, salvo que se
indique lo contrario:

- **Ruta muerta / inalcanzable**: `AnalisisView.put` y `.delete`
  (`views.py:172-221`) esperan `kwargs['pk']`, pero la única ruta registrada
  para esa vista es `path('me/analsis', ...)` sin segmento de id
  (`urls.py:37`). **Comprobado**: `PUT /me/analsis/5` devuelve 404 — esa
  ruta con id no existe. El código de actualizar/eliminar un análisis
  nunca puede ejecutarse tal como está enrutado.
- **Bug de atributo** en `Analisis.__str__` (`models.py:15`): usa
  `self.id_user.username`, pero el campo del modelo se llama `user`
  (`models.py:5`), no `id_user`. Cualquier intento de imprimir o mostrar un
  objeto `Analisis` (admin de Django, logs, `repr()`) lanzará
  `AttributeError`. *(Comprobado por lectura; no se disparó en runtime
  porque requeriría el admin de Django con BD conectada.)*
- **`Analisis.objects.get(id=kwargs['pk'])`** en `put`/`delete`
  (`views.py:177`, `207`) no tiene `try/except` ni usa `get_object_or_404`:
  si el id no existe, Django devuelve un 500 sin manejar en vez de un 404
  limpio. Aplica también si algún día se arregla el ruteo del punto
  anterior.
- **Import muerto**: `from sklearn.decomposition import PCA`
  (`views.py:15`) se importa pero **no se usa en ningún lugar del archivo**
  (comprobado con búsqueda en todo `views.py`). Es una dependencia pesada
  (scikit-learn + scipy) cargada en cada arranque del proceso sin ningún
  beneficio.
- **Imports duplicados**: `views.py` importa `APIView`, `Response`,
  `status`, `IsAuthenticated`, `kmeans_custom` y `lexicon` dos veces cada
  uno (líneas 1-9 y 16-24) — inofensivo pero es ruido/code smell.
- `ttapi/kmeans-copia.py` es, tal como su nombre indica, una copia de
  `ttapi/lexicon.py` (el módulo, no el dict) con diferencias triviales
  (lista de puntuación a eliminar). Código muerto duplicado.
- `ttapi/__pycache__/*.pyc` está **versionado en git** (10 archivos
  compilados, comprobado con `git status`/`git log`) — no debería estar en
  el repo; indica que nunca hubo un `.gitignore` para Python.
- No hay `.gitignore` en absoluto en el repo (solo hay `.gitattributes`).
- No hay ningún test automatizado (`tests.py` no existe o está vacío — no
  se encontró en el árbol de archivos).

## 5. Seguridad *(comprobado por lectura directa del código fuente)*

- **Credenciales de base de datos en texto plano en el repositorio**,
  presentes desde el primer commit (`71f963c`) y modificadas en commits
  posteriores (`d1db4de`, `d44cf69`, `efdadbe`) — es decir, están en **todo
  el historial de git**, no solo en el HEAD actual. No se imprimen aquí por
  la regla acordada; están en `ttapi/settings.py` (bloque `DATABASES`).
  Esto es crítico: cualquiera con acceso al repo original (o a un fork)
  tiene el usuario y password de un MySQL expuesto a internet (host público,
  puerto 3306 abierto).
- `SECRET_KEY` de Django hardcodeada en el código (`settings.py:9`), también
  en todo el historial.
- `DEBUG = True` (`settings.py:12`) — en producción expondría tracebacks
  completos con rutas del sistema y, potencialmente, las mismas credenciales
  de BD en una página de error 500.
- `ALLOWED_HOSTS = ['*']` y `CORS_ALLOW_ALL_ORIGINS = True`
  (`settings.py:14-16`) — sin restricción de origen, aceptable en desarrollo
  pero no para producción.
- `ClusterSentimentAnalysisView` y `EmotionSimulationView` tienen
  `permission_classes = [AllowAny]` — el endpoint de clustering (que hace
  hasta 7 corridas de K-means por petición) es público y sin rate limiting;
  es una vía de abuso/DoS trivial tal como está. *(Razonado, no se intentó
  explotar.)*

## 6. Resumen de lo comprobado vs. lo supuesto

| Afirmación | Estado |
|---|---|
| El endpoint de clustering responde 200 con JSON coherente | Comprobado (curl real) |
| El mismo request produce resultados distintos entre llamadas | Comprobado (3 llamadas idénticas, resultados distintos) |
| `alegria` sin tilde no matchea el lexicon | Comprobado por el código (`lexicon.py` usa tildes, `views.py` no normaliza) |
| PUT/DELETE de `Analisis` son inalcanzables por el ruteo actual | Comprobado (404 real) |
| `models.py:15` lanza `AttributeError` si se invoca | Deducido por lectura; no se disparó en runtime (requiere BD) |
| Las rutas de registro/login funcionan contra la BD real | No verificado (no se intentó conectar a la BD de terceros) |
| El objetivo original era un clasificador de sentimiento por emoción dominante | Supuesto, inferido del código — no hay documento de reporte en el repo |
