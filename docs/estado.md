# Estado — SentiK (post-reordenamiento, pre-Fase 3)

> Fecha: 2026-12-13 (revisión 2, tras tus correcciones). Rama:
> `refactor/estructura` (pusheada hasta `10f4b0f`, inclusive). Todo lo
> marcado **Comprobado** se verificó corriendo código real (pruebas,
> `python -c`, `pip-audit`, `gitleaks`, fetch directo a fuentes externas)
> en esta sesión; lo marcado **Supuesto/Razonado** es deducción por
> lectura, sin ejecución. No se modificó código para este análisis — es el
> mismo criterio que `docs/analisis.md`, que queda como histórico (describe
> la estructura `ttapi/` anterior al reordenamiento; este documento
> describe el estado actual `accounts/` + `analysis/` + `config/`).

---

## 0. Objetivo real del producto (agregado en esta revisión)

El objetivo no es solo "una API de análisis de sentimiento": es un frontend
en React donde el usuario escribe o pega una frase y ve (a) un porcentaje
por emoción y (b) una conclusión en lenguaje natural. Las emociones
pedidas son 8: **alegría, tristeza, ira, sorpresa, miedo, disgusto, amor y
neutral** (las 6 de Ekman que ya usa el lexicon, más amor y neutral, que
hoy no existen como dimensión propia en el sistema).

### 0.1 Qué motor puede producir cada emoción

| Emoción | Motor actual | Motor preentrenado candidato |
|---|---|---|
| Alegría, tristeza, ira, sorpresa, miedo, disgusto | `analysis/data/lexicon.py` (las 6 dimensiones que ya existen) | `pysentimiento/robertuito-emotion-analysis` — Ekman + neutral sobre tuits en español (TASS 2020), **Comprobado por fetch** que su tarjeta de modelo lista exactamente esas 6 clases |
| Amor | **No existe** — el lexicon solo tiene 6 dimensiones, no hay columna de "amor" | GoEmotions tiene `love` como categoría propia (una de 27). Ningún modelo en español "de caja" confirmado la expone directo; la opción más cercana es afinar sobre GoEmotions en español (ver 0.3) o aproximarla con un sub-lexicon de palabras de cariño |
| Neutral | Implícito: frase sin match → vector cero, sin etiqueta explícita | GoEmotions tiene `neutral` como categoría propia. También se puede aproximar con un umbral de confianza sobre cualquier clasificador (si ninguna clase supera X%, es neutral) |

La propia tarjeta de `pysentimiento/robertuito-emotion-analysis` dice en su
texto "seis emociones de Ekman más una clase neutral", pero **solo lista 6
etiquetas** (anger, disgust, fear, joy, sadness, surprise) — inconsistencia
confirmada por fetch directo a la tarjeta, no asumida. No verifiqué el
`config.json` del modelo (no estaba enlazado desde la página), así que no
doy por buena la lista de 6 como el `id2label` exacto sin esa confirmación.

### 0.2 Porcentajes: K-means vs. modelo nuevo — ¿suman 100?

**Con el lexicon/K-means actual:** hoy el pipeline no calcula un porcentaje
por frase — agrupa varias frases y devuelve el centroide (promedio) de cada
cluster, en la escala arbitraria del lexicon (valores hasta 100, sin
normalizar). Para una sola frase lo natural es saltarse el clustering
(que es para agrupar lotes, no para puntuar una frase) y normalizar
directamente el vector sumado: `porcentaje_i = vector_i / sum(vector) * 100`.
Si no hay match (vector todo cero), hay que decidir explícitamente que eso
es "100% neutral" — hoy ese caso simplemente descarta la frase. Esto sí
suma 100 por construcción (normalización lineal simple), pero **no es una
probabilidad calibrada**: es solo la proporción del puntaje bruto que le
tocó a cada emoción; dos palabras de la misma emoción pesan el doble que
una, sin ningún fundamento estadístico.

**Con un modelo preentrenado:** la salida nativa de un clasificador es
`softmax(logits)`, que por definición matemática suma 1.0 (100%) sobre las
clases que el modelo conoce. Si el modelo solo cubre 6 de las 8 emociones,
sumar "amor" y "neutral" desde otra fuente rompe la suma a 100 — hay que
**renormalizar** después de combinar: `pct_final_i = valor_i / sum(todos) * 100`.
Esto es una decisión de diseño pendiente de la Fase 3 (qué fuente aporta
amor/neutral y cómo se pesa frente al modelo), no solo una línea de código.

### 0.3 GoEmotions y `mrm8488/go_emotions-es-mt` — evaluación (comprobado por fetch directo)

| | GoEmotions (original, inglés) | `mrm8488/go_emotions-es-mt` (traducido) |
|---|---|---|
| Licencia | Apache 2.0, por herencia del repo `google-research/google-research` (no hay un `LICENSE` específico del dataset, pero el repo entero está bajo Apache 2.0 — confirmado leyendo ese archivo) | **Apache 2.0**, confirmado en la ficha de Hugging Face |
| Taxonomía | 27 categorías + neutral; incluye `love` y `neutral` como categorías propias — cubre las 8 emociones pedidas, directo | Misma taxonomía, traducida |
| Cómo se tradujo | — | Traducción automática con **EasyNMT** (la ficha no especifica el modelo exacto que usa EasyNMT por debajo); sin ninguna advertencia de calidad en la ficha |
| Calidad observada | — | **Mala en varios casos**, confirmado con ejemplos reales del propio visor de Hugging Face: `"WHY THE FUCK IS BAYLESS ISOING"` → `"POR QUÉ FUE EL FOLLADO ES LA BAYLESS ISOING"`; `"Dirty Southern Wankers"` → `"Sucio sureño Wankers"` — groserías/jerga mal traducidas |

**Conclusión:** la licencia no es obstáculo (Apache 2.0 en ambos). El
problema es la calidad de la traducción automática sin revisión humana:
sirve para prototipar barato, no para un producto serio sin medir qué
porcentaje de las ~54.3k filas tiene este tipo de problema, o sin filtrar
los casos rotos. No encontré, por fetch directo, un modelo en español ya
entrenado y listo que cubra las 8 emociones exactas de una sola vez. El
candidato más cercano es `mrm8488/electricidad-base-finetuned-go_emotions-es`
(afinado sobre ese mismo dataset traducido) — no evalué su calidad en esta
sesión; sería el primer candidato a probar si se decide ir por esta vía.

### 0.4 Contrato JSON propuesto (no implementado — a aprobar)

```
POST /analysis/emotion-score/      (nombre tentativo, a decidir)

Request:
{ "texto": "hoy me siento increíblemente feliz" }

Response 200:
{
  "texto": "hoy me siento increíblemente feliz",
  "emociones": {
    "alegria": 62.5, "tristeza": 0.0, "ira": 0.0, "sorpresa": 12.5,
    "miedo": 0.0, "disgusto": 0.0, "amor": 20.0, "neutral": 5.0
  },
  "emocion_dominante": "alegria",
  "conclusion": "Esta frase expresa principalmente alegría, con un componente menor de amor y sorpresa.",
  "motor": "lexicon" | "robertuito-emotion-analysis" | "combinado",
  "historial_guardado": true,
  "code": 200
}
```

Reglas: las 8 claves de `emociones` siempre presentes, `float` 0-100,
siempre suman 100 (± redondeo); `emocion_dominante` es la de mayor valor;
`conclusion` es una plantilla simple (top-1/top-2 sobre un umbral), no otro
modelo generativo, salvo que decidas lo contrario; `motor` identifica qué
produjo el resultado mientras convivan lexicon y modelo nuevo (tu decisión
C.4); `historial_guardado` (`bool`) siempre presente — `true` si el
análisis quedó guardado en Mongo, `false` si Mongo estaba caído y la
respuesta se devolvió igual sin guardar historial (resiliencia pedida en
la decisión C.3); error 400 si `texto` falta o es vacío, mismo formato que
las vistas ya existentes.

---

## 1. Arquitectura, árbol, endpoints y versiones actuales

### Stack (Comprobado — `uv run python -c "..."` + `pyproject.toml`)

| Paquete | Versión instalada |
|---|---|
| Python | 3.12.16 |
| Django | 5.2.20 (LTS) |
| djangorestframework | 3.17.2 |
| djangorestframework-simplejwt | 5.5.1 |
| django-cors-headers | 4.9.0 |
| mysqlclient | 2.3.2 |
| numpy | 2.5.5 |
| scikit-learn | 1.10.0 |
| python-dotenv | 1.2.4 |
| pytest / pytest-django | 9.2.0 / 4.14.0 |

### Árbol actual

```
sentik/
├── manage.py
├── pyproject.toml / uv.lock / .python-version
├── config/              # settings, urls raiz, asgi, wsgi
├── accounts/            # registro, login, usuario (sin modelo propio)
├── analysis/            # modelo Analisis, clustering, simulacion
│   ├── engines/         # kmeans.py, clustering.py
│   ├── data/            # lexicon.py, Frases.txt, LexiconSimple.csv
│   └── migrations/0001_initial.py   (generada, NO aplicada a ninguna BD)
├── docs/
│   ├── analisis.md      # historico, estructura ttapi/ anterior
│   └── estado.md         # este documento
└── tests/                # 11 pruebas, ver §4
```

### Endpoints (Comprobado — `tests/test_routes.py`, sin cambios de URL desde el reordenamiento)

| Método | Ruta | Vista | Auth |
|---|---|---|---|
| POST | `/register/` | `RegisterView` | pública |
| POST | `/login/` | `CustomTokenObtainPairView` | pública |
| GET | `/user/` | `UserDetailView` | JWT |
| PUT | `/user/update/` | `UpdateUserView` | JWT |
| DELETE | `/user/delete/` | `DeleteUserView` | JWT |
| POST | `/user/change-password/` | `ChangePasswordView` | JWT |
| GET | `/me/` | `MeView` | JWT |
| POST | `/emotions/simulate/` | `EmotionSimulationView` | pública (mock) |
| POST | `/emotions/analasis/` | `ClusterSentimentAnalysisView` | **pública** |
| GET/POST/PUT/DELETE | `/me/analsis` | `AnalisisView` | JWT (PUT/DELETE inalcanzables, ver §3) |

---

## 2. Hallazgos del análisis original — estado actual

| # | Hallazgo original (`docs/analisis.md`) | Estado | Evidencia |
|---|---|---|---|
| 1 | Sin `requirements.txt`/`pyproject.toml` | **Resuelto** | `pyproject.toml` + `uv.lock`, commit `a8e26bc` |
| 2 | Sin pruebas automatizadas | **Resuelto** | `tests/` (11 pruebas), commits `a8e26bc`, `08368be`, `3acfea2` |
| 3 | Sin `migrations/` para `Analisis` | **Parcial** | `analysis/migrations/0001_initial.py` generada (commit `7fa00e1`), **no aplicada** a ninguna BD — sigue sin confirmar si la tabla existe en el MySQL remoto |
| 4 | `kmeans-copia.py` y `kmeanssimple.py`: código muerto duplicado | **Resuelto** | Borrados en `7fa00e1` |
| 5 | Un solo app `ttapi` mezclando config/auth/dominio | **Resuelto** | Separado en `config/`, `accounts/`, `analysis/` (`7fa00e1`) |
| 6 | Import muerto `from sklearn.decomposition import PCA` | **Resuelto** (efecto colateral del split) | No aparece en `analysis/views.py` ni `analysis/engines/clustering.py` |
| 7 | Imports duplicados en `views.py` | **Resuelto** (efecto colateral) | `accounts/views.py` y `analysis/views.py` sin duplicados (revisado a ojo) |
| 8 | Sin `.gitignore`, `__pycache__` versionado | **Resuelto** (ya estaba resuelto antes de esta sesión) | `.gitignore` existe (`.env`, `__pycache__/`, `.venv/`, etc.); `git ls-files \| grep pycache` → vacío |
| 9 | Credenciales de BD y `SECRET_KEY` hardcodeadas en `settings.py` | **Resuelto** (corregido en esta revisión: ver nota abajo) | Ver "Nota sobre el historial" después de esta tabla |
| 10 | `DEBUG = True` | **Pendiente** | `config/settings.py:19` |
| 11 | `ALLOWED_HOSTS=['*']`, `CORS_ALLOW_ALL_ORIGINS=True` | **Pendiente** | `config/settings.py:21,23` |
| 12 | Endpoints de clustering/simulación públicos sin rate limit | **Pendiente** | `AllowAny` en ambas vistas, sin `DEFAULT_THROTTLE_CLASSES` en `REST_FRAMEWORK` |
| 13 | `PUT`/`DELETE` de `Analisis` inalcanzables (sin `pk` en la URL) | **Pendiente** | `analysis/urls.py:11` vs `analysis/views.py:84,114` (ahora numeradas distinto, mismo bug) |
| 14 | `Analisis.__str__` usa `self.id_user` inexistente | **Pendiente** | `analysis/models.py:15` |
| 15 | `kmeans_custom` no determinista (sin semilla) | **Pendiente** | `analysis/engines/kmeans.py:28`; las pruebas fijan la semilla solo en el test, no en producción (comentario explícito en `tests/test_endpoints.py`) |
| 16 | Sin mapeo cluster → etiqueta de sentimiento ("Cluster 1" en vez de "Alegría") | **Pendiente** | `analysis/engines/clustering.py` (función `analizar_sentimientos`) |
| 17 | Sin dataset etiquetado ni métrica de evaluación | **Pendiente** | No existe en el repo |
| 18 | `package-lock.json` basura sin `package.json` | **Pendiente** (no se tocó) | Sigue en la raíz |

**Nota sobre el historial (corrección del hallazgo #9):** el documento
anterior decía que las credenciales seguían en "todo el historial de git,
sin reescribir por regla del proyecto". Eso estaba mal: me corregiste que
el historial de SentiK **sí se reescribió con `git-filter-repo`** y se
verificó con `gitleaks`, antes de esta sesión. Volví a comprobarlo yo
mismo, sin imprimir ningún valor:

- Los 4 hashes que cité (`71f963c`, `d1db4de`, `d44cf69`, `efdadbe`) **ya no
  existen** en este repo: `git cat-file -t <hash>` devuelve
  `fatal: Not a valid object name` para los cuatro. Pertenecían al
  repositorio original, previo a la reescritura (`git-filter-repo` cambia
  todos los hashes aguas abajo del punto que toca).
- Corrí `gitleaks detect --source . --log-opts="--all" --redact` (con
  `--redact` para no imprimir ningún secreto) sobre el historial actual
  (18 commits, desde `ed83022` hasta `10f4b0f`): **"no leaks found"**.
- `.env` nunca aparece en el historial actual (`git log --all --oneline --
  .env` → vacío).
- Esto **no** significa que la exposición original no haya ocurrido: la
  reescritura limpia el repositorio hacia adelante, pero cualquiera que
  haya clonado el repo original antes de la reescritura pudo quedarse con
  una copia de esas credenciales. Lo único pendiente, como ya me dijiste,
  es que tu compañero rote las credenciales que estuvieron expuestas.

---

## 3. Problemas nuevos encontrados en esta sesión

Verificado con `pip-audit`, pruebas propias y una segunda opinión de Copilot CLI (ver §8), cada hallazgo de Copilot fue re-verificado por mí antes de incluirlo; descarté uno falso positivo (nota al final).

### Seguridad

| Hallazgo | Severidad | Evidencia |
|---|---|---|
| **3 CVEs reales en `djangorestframework==3.17.2`**: CVE-2026-114138 (DoS por `Accept` header sin límite, CVSS 7.5), CVE-2026-114136 (agotamiento de memoria vía charset del `Content-Type`, CVSS 7.5), CVE-2026-114137 (revocación de token falla silenciosamente en modelo proxy, CVSS 7.4). Corregidas en 3.18.2/3.18.3 | **Alta** | `uvx pip-audit` (Comprobado), detalle de cada CVE vía fuentes públicas (ver Sources al final de mi mensaje previo) |
| `DEBUG = True` en lo que parece ser la config de producción (lee secretos de `.env` real) | Alta | `config/settings.py:19` |
| `ALLOWED_HOSTS = ['*']` y `CORS_ALLOW_ALL_ORIGINS = True` | Media | `config/settings.py:21,23` |
| Excepciones devueltas crudas al cliente (`'error': str(e)`) | Media | `analysis/views.py:41-43` — **Comprobado**: `POST /emotions/analasis/` con `{"textos": ["feliz", 123]}` devuelve 500 con `{"error": "'int' object has no attribute 'lower'"}`, filtrando detalle interno de implementación |
| `ClusterSentimentAnalysisView` (hasta 7 corridas de k-means por request) y `EmotionSimulationView` son `AllowAny`, sin throttling | Media (DoS trivial) | `analysis/views.py`, sin `DEFAULT_THROTTLE_CLASSES` en `REST_FRAMEWORK` (`config/settings.py`) |
| `SIMPLE_JWT['ACCESS_TOKEN_LIFETIME']` de 12 horas, sin blacklist de access tokens (solo de refresh) | Baja | `config/settings.py:148` |

### Validación de entradas

- `ClusterSentimentAnalysisView` valida que `textos` sea una lista no vacía, pero no valida que cada elemento sea `str` → **Comprobado**: un elemento no-string provoca 500 (ver arriba), no 400.
- Sin límite de tamaño en `textos` ni en la longitud de cada texto — un payload con miles de frases largas multiplica el costo de las hasta 7 corridas de k-means por request (razonado, no se intentó un DoS real).
- `EmotionSimulationView` acepta cualquier `texto` sin límite de longitud.

### Manejo de errores

- Confirmado arriba: la vista de clustering expone el mensaje de excepción Python crudo al cliente en el 500.
- `AnalisisView.put`/`.delete` usan `Analisis.objects.get(id=kwargs['pk'])` sin `try/except` ni `get_object_or_404` — un id inexistente lanzaría `Analisis.DoesNotExist` sin capturar → 500 (no probado en runtime porque la ruta no acepta `pk`, ver hallazgo #13 de la tabla anterior; sigue siendo un problema latente si se arregla el ruteo sin arreglar esto).

### Modelo de datos

- `Analisis.__str__` rompe con `AttributeError` si se invoca (admin, logs, `repr()`) — bug heredado, no tocado.
- Sin migración aplicada a ninguna BD: no se sabe si la tabla `ttapi_analisis` vieja existe en el MySQL remoto con datos reales. No se intentó conectar a esa BD en esta sesión.

### Dependencias vulnerables

- Única vulnerabilidad real encontrada: `djangorestframework==3.17.2` (3 CVEs, ver tabla de arriba). El resto del árbol de dependencias (Django 5.2.20, simplejwt 5.5.1, cors-headers 4.9.0, mysqlclient 2.3.2, numpy, scikit-learn) no mostró vulnerabilidades conocidas en `pip-audit`.

### Deuda del reordenamiento

- `analysis/urls.py` registra **dos rutas con el mismo `name='emotion-simulation'`** (`/emotions/simulate/` y `/emotions/analasis/`) — bug preexistente, preservado intencionalmente para no cambiar resultados en el commit de movimiento. **Comprobado**: `reverse('emotion-simulation')` devuelve `/emotions/analasis/`, no `/emotions/simulate/` — si algo empieza a usar `reverse()`/`{% url %}` con ese nombre, apuntará silenciosamente a la vista equivocada.
- Comentario obsoleto en `analysis/serializers.py` (`AnalisisSerializer.Meta`) menciona excluir `'id_user'`, un campo que nunca existió con ese nombre en el serializer — vestigio cosmético del código original, sin impacto funcional.
- `config/settings_test.py` usa variables de entorno *dummy* (`setdefault`) para `DB_*`/`DJANGO_SECRET_KEY` si no están puestas, y luego sobreescribe `DATABASES` a SQLite — funciona, pero es un acoplamiento un poco frágil (si alguien quita el `setdefault`, los tests fallan en un entorno sin `.env`).

### Descartado (falso positivo de la segunda opinión)

Copilot señaló que `UpdateUserSerializer` (con `UniqueValidator` en `email`) rechazaría a un usuario actualizando su perfil con su propio email sin cambios. **Verificado y es falso**: DRF excluye automáticamente la instancia enlazada (`serializer.instance`) del chequeo de unicidad cuando el serializer se usa para actualizar, así que `UpdateUserSerializer(user, data={...'email': user.email...})` sí es válido (comprobado con un `User` real contra SQLite en memoria).

---

## 4. Cobertura real de pruebas

**Comprobado con `pytest-cov`**: 78% de líneas cubiertas en `accounts/` + `analysis/` + `config/`, 11 pruebas, 2.4s.

| Archivo | Cobertura | Qué falta |
|---|---|---|
| `accounts/views.py` | 61% | `UserDetailView`, `UpdateUserView`, `DeleteUserView`, `ChangePasswordView`, `MeView` — ninguna tiene prueba propia |
| `analysis/views.py` | 51% | `AnalisisView` completa (GET/POST/PUT/DELETE) sin pruebas; la rama de error "k > n_textos" de `ClusterSentimentAnalysisView` tampoco |
| `analysis/engines/clustering.py` | 98% | Solo falta la línea del `raise` por k > n_textos (ver abajo) |
| `analysis/serializers.py` | 79% | `AnalisisSerializer.create()` no se prueba |
| `accounts/serializers.py` | 97% | Una rama de validación sin probar |

**Casos que faltan y por qué importan:**
1. Registro con username/email duplicado, o `password != password2` — ninguna prueba negativa de `RegisterSerializer`.
2. `AnalisisView` completo: crear/listar/actualizar/eliminar un análisis real, incluyendo el caso 403 (análisis de otro usuario) y 404/500 por id inexistente.
3. `UpdateUserView`, `DeleteUserView`, `ChangePasswordView`, `MeView` — cero cobertura de contrato HTTP.
4. La rama "k > n_textos" en `AnalisisClusteringError`: no se encontró ningún input que la dispare en la práctica (el bucle de `encontrar_k_optimo` ya limita `k` a `min(max_k, len(data))`, así que puede ser código muerto — valdría la pena confirmarlo con un test que lo intente forzar antes de darlo por necesario).
5. Ningún test de entrada no-string en `textos` (el 500 confirmado arriba no tiene regresión que lo detecte si se "arregla" accidentalmente de forma distinta).
6. Ninguna prueba sobre acentos/puntuación/negación del motor de sentimiento (ver §5).

---

## 5. Calidad del análisis de sentimiento (comprobado con ejemplos reales)

Corrido contra `analysis/engines/clustering.obtener_sentimiento` y el lexicon real (536 palabras). Entrada y salida literales:

| Entrada | Palabras que matchean el lexicon | ¿Descartado? |
|---|---|---|
| `"estoy muy feliz hoy"` | `feliz` | No |
| `"ESTOY MUY FELIZ HOY"` (mayúsculas) | `feliz` | No — `.lower()` lo normaliza bien |
| `"estoy muy alegria"` (sin tilde) | *(ninguna)* | **Sí** — la clave del lexicon es `"alegría"` con tilde, el texto sin tilde no matchea |
| `"estoy muy alegría"` (con tilde) | `alegría` | No |
| `"feliz."` (punto pegado) | *(ninguna)* | **Sí** — `"feliz."` ≠ `"feliz"` |
| `"¡feliz!"` / `"feliz,"` / `'"feliz"'` | *(ninguna)* | **Sí**, mismo problema con cualquier signo pegado |
| `"no estoy feliz"` (negación) | `feliz` | No — **el vector es idéntico al de `"estoy feliz"` sin negación**, el sistema no detecta la negación en absoluto |
| `"estoy feliz 😊"` (emoji) | `feliz` | No — el emoji simplemente no matchea nada y se ignora sin error, pero tampoco aporta señal |
| `"xyz qwerty asdf"` (sin palabras del lexicon) | *(ninguna)* | **Sí** — vector cero, la frase se descarta de la respuesta del clustering (`np.any(vector_emocional)` es `False`) |

**Conclusiones concretas:**
- Mayúsculas: resuelto por el `.lower()` existente.
- Acentos: **no resuelto** — cualquier palabra sin tilde donde el lexicon la tiene con tilde (o viceversa) no matchea. Dado que el lexicon mezcla ambas formas de forma inconsistente, esto es una fuente de falsos negativos significativa.
- Puntuación: **no resuelto** — tokenización es `texto.lower().split()`, sin quitar signos.
- Negación: **no implementado en absoluto** — no hay ninguna lógica de negación en el pipeline; `"no estoy feliz"` se clasifica igual que `"estoy feliz"`. Esto es un problema de fondo del enfoque (bag-of-words sin análisis sintáctico), no un bug puntual.
- Emojis: ignorados silenciosamente (ni ayudan ni rompen nada).
- Texto sin palabras del lexicon: la frase completa se descarta de la respuesta (no aparece ni en `palabras` ni afecta `clusters`), sin aviso al usuario de que su frase fue ignorada.

---

## 6. Decisiones ya tomadas (confirmadas por ti en esta revisión)

1. **DRF**: actualizar a `>=3.18.3` ahora, en un commit aparte, con pruebas y `pip-audit` limpio antes de dar el paso siguiente.
2. **No hay despliegue real todavía.** `DEBUG`, `ALLOWED_HOSTS` y CORS se controlan por variables de entorno, con valores seguros por defecto (`DEBUG=False`, sin `ALLOWED_HOSTS=['*']`, sin `CORS_ALLOW_ALL_ORIGINS`) y `localhost`/`127.0.0.1` habilitado para desarrollo local.
3. **No conectarse a la BD remota ni usar PostgreSQL.** Vas a usar **MongoDB y Redis locales con Docker Compose**, para aprender esas tecnologías (reemplaza la decisión de Postgres de la revisión anterior). Reparto:
   - **MongoDB**: historial de análisis y resultados (frase, motor, porcentajes por emoción, conclusión, versión del modelo, fecha) — ver comparación de librería en §7.0.
   - **Redis**: caché de resultados por frase (clave = hash de la frase normalizada + motor + versión del modelo, con TTL) y el contador del throttling de DRF.
   - **SQLite** se queda para lo interno de Django (admin, auth, migraciones) — no hay BD relacional de dominio.
   - Credenciales y URLs de Mongo/Redis por variables de entorno; sin puertos expuestos fuera de `localhost`, con contraseña en el `docker-compose.yml`.
   - Resiliencia: si Redis cae, la API sigue respondiendo sin caché (no debe tirar 500 por eso); si Mongo cae, la API devuelve el análisis igual y avisa explícitamente que no se guardó el historial (campo en la respuesta, no un error silencioso).
   - Pruebas contra Mongo/Redis: con mocks o contenedores de prueba, nunca contra datos reales.
4. **K-means se conserva como línea base** y se agrega un clasificador preentrenado aparte; el sistema debe poder usar uno solo o ambos (de ahí el campo `"motor"` en el contrato JSON de §0.4).
5. **Copilot**: aprobado para delegar, una tarea a la vez, revisando cada diff antes de commitear — así se va a trabajar la lista de abajo.

## 7. Plan priorizado hasta terminar (reordenado: seguridad → bugs → medir el k-means actual → normalizar texto y volver a medir → motores/BD/front/README)

### 7.0 MongoDB: `django-mongodb-backend` vs. `pymongo` + repositorio (comprobado por documentación oficial, no implementado)

| | `django-mongodb-backend` (oficial de MongoDB) | `pymongo` directo + capa de repositorio |
|---|---|---|
| Qué es | Backend de base de datos para el ORM de Django — permite usar `models.Model`, `QuerySet`, migraciones, etc. contra Mongo | Driver oficial de Mongo sin ORM; se escribe una clase propia (`AnalisisHistorialRepository` o similar) que envuelve `insert_one`/`find`/etc. |
| Compatibilidad con Django | **Acoplamiento estricto de versión**: la línea `5.2.x` del backend requiere exactamente Django 5.2; la documentación oficial ya dice que las versiones nuevas del backend (6.x) requieren Django 6.1 — cada upgrade de Django futuro depende de que el backend publique su línea equivalente primero | Ninguno — `pymongo` no depende de qué versión de Django uses |
| Transacciones | Las consultas corren en autocommit; las APIs de transacciones de Django no están soportadas igual que en SQL, y la API de transacciones propia del backend requiere un replica set o cluster con sharding | No aplica — nuestro caso es un documento por análisis, sin necesidad de transacción multi-documento |
| Migraciones | No soporta `migrate --fake-initial`, no envuelve el DDL en transacción, los cambios a `EmbeddedModelField` no siempre se registran | No aplica — no hay esquema fijo que migrar, Mongo es schemaless y nuestro documento es simple |
| Relación con el resto del proyecto | Nuestros modelos de dominio (`User`, `Analisis`) seguirían en SQLite/Django ORM; el historial en Mongo **no** necesita `ForeignKey` real hacia ellos (alcanza con guardar el `user_id` como campo plano) | Mismo resultado, sin forzar un segundo "sabor" de ORM en el proyecto |
| Madurez para este caso | Pensado para cuando se quiere seguir usando el ORM de Django tal cual sobre Mongo (joins, querysets complejos) | Más simple para un caso de uso de "append-only log de resultados", que es exactamente lo que necesitamos |

**Recomendación: `pymongo` + capa de repositorio.** El historial de análisis es un caso de uso simple (insertar un documento, listar/filtrar por usuario o fecha), sin necesidad de joins, transacciones ni migraciones de esquema — justo lo que `django-mongodb-backend` resuelve pero a costa de un acoplamiento de versión estricto con Django (cada upgrade de Django futuro queda condicionado a que el backend publique la línea equivalente) y de limitaciones conocidas en transacciones/migraciones que no nos hacen falta. Una capa de repositorio propia sobre `pymongo` es menos "mágica", pero más simple de mantener y coherente con el patrón que ya usamos en `analysis/engines/` (motor desacoplado de la vista). No implementado — queda para cuando se autorice el Bloque E.

Sources:
- [MongoDB Compatibility — django-mongodb-backend](https://www.mongodb.com/docs/languages/python/django-mongodb/current/compatibility)
- [Known issues and limitations — django-mongodb-backend](https://django-mongodb-backend.readthedocs.io/en/latest/topics/known-issues/)
- [Release notes — django-mongodb-backend v5.2](https://www.mongodb.com/docs/languages/python/django-mongodb/v5.2/reference/release-notes/)

### Cuándo Mongo/Redis conviene y cuándo no (frente a una BD relacional)

- **Mongo conviene** para el historial de análisis porque cada documento es independiente, de forma variable (el "motor" que lo generó puede tener campos distintos: lexicon vs. clasificador), se escribe mucho más de lo que se actualiza, y no necesitamos integridad referencial estricta ni transacciones entre historial y usuario.
- **Mongo NO convendría** si en algún momento se necesita hacer consultas relacionales complejas sobre el historial (ej. "análisis de usuarios que también hicieron X otra cosa", joins reales) o si se necesita integridad referencial fuerte (que un análisis no pueda existir sin su usuario, garantizado por la BD) — ahí una tabla en una BD relacional es más apropiada.
- **Redis conviene** para caché (datos derivados, recalculables, con TTL) y para contadores de throttling (volátiles por diseño) — en ambos casos, perder los datos de Redis no es una pérdida real, solo un recálculo.
- **Redis NO convendría** como fuente de verdad de nada que no se pueda recalcular o que necesite persistencia garantizada — por eso el historial va a Mongo, no a Redis.
- **Una BD relacional (SQLite/Postgres/MySQL) sigue siendo mejor** para datos con relaciones fuertes y consultas estructuradas — por eso `User` y, si se decide mantenerlo, el modelo `Analisis` actual quedan en SQLite (Django ORM), y no se fuerza todo a Mongo solo porque "ya estamos usando Mongo para otra cosa".

### Bloque A — Seguridad y dependencias (primero, antes que nada)

| # | Qué | Por qué | Esfuerzo | Riesgo | Depende de | Hecho cuando... | Quién |
|---|---|---|---|---|---|---|---|
| 1 | Actualizar `djangorestframework` a `>=3.18.3` | 3 CVEs reales (DoS, agotamiento de memoria, revocación de token) en endpoints ya `AllowAny` | Bajo | Bajo | — | `uv sync` sin romper pruebas, `pip-audit` limpio | **Claude** (empieza ahora, ver abajo) |
| 2 | `DEBUG`/`ALLOWED_HOSTS`/CORS por variable de entorno, default seguro + `localhost` en dev | Exposición de trazas y config interna (decisión C.2 ya tomada) | Bajo | Bajo | #1 | Con `.env` vacío de esas variables, el server no se cae y queda seguro por defecto; con `DEBUG=1` local, sigue funcionando para desarrollo | Claude |
| 3 | Throttling (`DEFAULT_THROTTLE_CLASSES`) en los endpoints `AllowAny` | DoS trivial confirmado por diseño (sin límite) | Bajo | Bajo | — | Test de "N+1 peticiones rápidas → 429" pasa | Copilot |

### Bloque B — Bugs confirmados (después de seguridad)

| # | Qué | Por qué | Esfuerzo | Riesgo | Depende de | Hecho cuando... | Quién |
|---|---|---|---|---|---|---|---|
| 4 | Dejar de exponer `str(e)` crudo al cliente en `analysis/views.py` | Filtra detalle interno (confirmado con ejemplo real, §3) | Bajo | Bajo | — | El 500 ya no incluye el mensaje de excepción Python; test lo confirma | Copilot |
| 5 | Validar que cada elemento de `textos` sea `str` | 500 confirmado con `123` en la lista | Bajo | Bajo | — | El mismo caso da 400 con test de regresión | Copilot |
| 6 | Arreglar ruteo de `AnalisisView` (`<int:pk>`) + `get_object_or_404`/permiso | PUT/DELETE inalcanzables desde el código original | Medio | Bajo | — | 404 limpio en id inexistente, 403 en ajeno, tests lo cubren | Copilot, revisado por Claude |
| 7 | Arreglar `Analisis.__str__` (`id_user` → `user`) | `AttributeError` garantizado si se usa | Trivial | Ninguno | — | Test instancia el modelo y llama `str()` sin error | Copilot |
| 8 | Arreglar el nombre de URL duplicado (`name='emotion-simulation'` en dos rutas) | `reverse()` apunta silenciosamente a la ruta equivocada (confirmado, §3) | Trivial | Bajo (solo nombres internos de ruta, no cambia URLs públicas) | — | `reverse('emotion-simulation')` y un nuevo nombre para la otra ruta dan cada uno su URL correcta, con test | Copilot |

### Bloque C — Conjunto de evaluación y medición del k-means ACTUAL (antes de tocar el preprocesamiento)

| # | Qué | Por qué | Esfuerzo | Riesgo | Depende de | Hecho cuando... | Quién |
|---|---|---|---|---|---|---|---|
| 9 | Armar un conjunto de evaluación pequeño pero etiquetado a mano (sin scraping de Reddit, sin GoEmotions todavía) — frases propias o de `Frases.txt`, con la emoción dominante que un humano les asignaría | Sin esto no hay forma de medir si el sistema mejora o empeora (hallazgo original #17) | Medio | Bajo | — | Un archivo versionado con N frases + etiqueta esperada, revisado por ti | Claude (diseño del set), con tu revisión |
| 10 | Medir el k-means/lexicon **actual, sin tocar nada**, contra ese conjunto (accuracy simple: ¿la emoción con mayor puntaje coincide con la etiqueta humana?) | Línea base real antes de cualquier cambio — hoy no existe ninguna métrica (hallazgo original #17) | Medio | Bajo | #9 | Un número de accuracy (o lo que sea aplicable) documentado, reproducible con un comando | Claude |

### Bloque D — Normalizar texto y volver a medir (recién después de tener la línea base)

| # | Qué | Por qué | Esfuerzo | Riesgo | Depende de | Hecho cuando... | Quién |
|---|---|---|---|---|---|---|---|
| 11 | Normalizar acentos y quitar puntuación antes de buscar en el lexicon | Fuente de falsos negativos confirmada con ejemplos reales (§5) | Bajo-Medio | Bajo | #10 (para poder comparar antes/después) | Los ejemplos de §5 ("alegria" sin tilde, "feliz.") matchean, con test de regresión | Copilot |
| 12 | Volver a correr la medición del Bloque C sobre el mismo conjunto, con la normalización aplicada | Para saber si el cambio realmente mejora algo, no solo "se ve mejor" | Bajo | Bajo | #9, #11 | Comparación antes/después documentada (aunque sea "mejoró de X% a Y%") | Claude |
| 13 | Separar las pruebas que faltan (§4): `AnalisisView` CRUD completo, vistas de `accounts/` restantes, registro negativo | Cobertura real 78%, rutas de usuario casi sin probar | Medio | Bajo | — | Cobertura de `accounts/views.py` y `analysis/views.py` ≥ 85% | Copilot |

### Bloque E — Mongo, Redis, motores, frontend, README (al final, en este orden)

| # | Qué | Por qué | Esfuerzo | Riesgo | Depende de | Hecho cuando... | Quién |
|---|---|---|---|---|---|---|---|
| 14 | Docker Compose con MongoDB y Redis locales (sin Postgres, decisión C.3), sin puertos expuestos fuera de `localhost`, con contraseña y credenciales por variable de entorno | Base para aprender ambas tecnologías, como pediste; nada más depende de esto hasta que exista | Medio | Bajo (servicios nuevos, sin datos que perder) | — | `docker compose up` deja Mongo y Redis arriba y alcanzables solo desde `localhost`, con credenciales que vienen de `.env` | Claude |
| 15 | Repositorio de historial en Mongo (`pymongo` + capa propia, según §7.0): guardar frase, motor, porcentajes, conclusión, versión del modelo, fecha, `user_id` | Es el primer uso real de Mongo, y el historial de análisis es justo el caso donde conviene (§7.0) | Medio | Medio (definir el esquema de documento) | #14 | Un análisis se guarda y se puede listar por usuario; si Mongo está caído, la API igual devuelve el análisis y marca que no se guardó el historial (resiliencia pedida) | Claude (diseño del repositorio), Copilot (CRUD acotado) |
| 16 | Caché de resultados por frase + throttling de DRF, ambos sobre Redis (clave = hash de frase normalizada + motor + versión del modelo, con TTL) | Evita recalcular lo mismo y resuelve el throttling pendiente del Bloque A de forma centralizada | Medio | Bajo | #14 | Pedir la misma frase dos veces no recalcula (se ve en logs/tiempo de respuesta); si Redis cae, la API sigue respondiendo sin caché y sin romper el throttling (falla abierto, no cerrado) | Copilot, revisado por Claude |
| 17 | Agregar el clasificador preentrenado (pysentimiento/robertuito-emotion-analysis u otro, según valide la evaluación) como motor alternativo/adicional al lexicon | Decisión C.4: conservar k-means + agregar un clasificador, uno o ambos usables | Alto | Medio (dependencia pesada — torch; definir cómo conviven amor/neutral, §0.2) | Bloque C/D (línea base para comparar), tu aprobación del enfoque exacto | El nuevo endpoint (§0.4) devuelve `emociones` que suman 100 con cualquiera de los motores, medido contra el mismo conjunto del Bloque C | Claude (diseño e integración del modelo), Copilot (piezas acotadas) |
| 18 | Frontend React mínimo (input de texto → porcentaje por emoción + conclusión, contrato de §0.4) | Es el objetivo real del producto (§0) | Alto | Medio | #17 (el endpoint tiene que existir primero) | El usuario escribe una frase y ve el resultado en el navegador | Claude (o a definir si lo haces tú) |
| 19 | Arreglar las rutas mal escritas (`/emotions/analasis/`, `/me/analsis`) | Error de tipeo heredado, preservado hasta ahora para no romper clientes existentes | Bajo | Medio (es un cambio de contrato público — rompe cualquier cliente que ya use la URL vieja) | #18 (coordinar con el frontend nuevo, que puede usar las rutas correctas desde el día uno) | Las rutas nuevas responden igual que las viejas; las viejas quedan documentadas como deprecadas o se retiran, según decidas | Claude, coordinado con el front |
| 20 | Borrar `package-lock.json` (basura sin `package.json`, hallazgo original #18) | No corresponde a ningún frontend real anterior; el frontend nuevo (#18) va a traer su propio `package-lock.json` real | Trivial | Ninguno | — | El archivo viejo no está; el nuevo frontend tiene el suyo | Claude |
| 21 | Crear `docs/aprendizaje.md` (sin Postgres — Mongo y Redis en su lugar; incluye la sección de "cuándo Mongo/Redis sí y cuándo no" de §7.0) | Registrar qué se aprendió del proceso completo (qué funcionó, qué no, decisiones de diseño) para quien retome el proyecto después | Bajo | Ninguno | Todo lo anterior | Documento escrito y revisado por ti al cerrar la Fase 3 | Claude |
| 22 | README del proyecto | Hoy no existe ninguno (hallazgo original §1: "no hay README") | Bajo | Ninguno | Todo lo anterior (para que el README describa el estado final, no uno intermedio) | Un README que explica qué es el proyecto, cómo levantarlo (Docker Compose) y cómo usar la API | Claude |

---

## 8. Gasto de Copilot y si valió la pena

- **Uso en esta sesión**: una sola invocación de solo lectura (`copilot -p "..." --allow-tool='read' --deny-tool='write' --deny-tool='shell'`), para una segunda opinión sobre seguridad, bugs y deuda del split.
- **Costo reportado por la propia CLI**: `AI Credits 1.4 (2m 1s)`, `Tokens ↑ 386.9k (317.4k cached) / ↓ 7.7k`.
- **¿Valió la pena?** Parcialmente. De sus ~10 hallazgos, verifiqué cada uno por mi cuenta antes de incluirlo en este documento:
  - **Confirmados y útiles**: el riesgo de `str(e)` filtrado al cliente (lo reprodujo con precisión de archivo:línea), y me recordó explícitamente volver a chequear el `PUT`/`DELETE` roto y el bug de `id_user` (ya los tenía del diagnóstico original, pero los repitió sin degradarlos).
  - **Nuevo y correcto**: señaló que un elemento no-`str` en `textos` podría romper `.lower()` — lo verifiqué y es real (confirmado con ejemplo HTTP real arriba), no estaba en el diagnóstico original.
  - **Falso positivo**: su hallazgo sobre `UpdateUserSerializer` y el email propio — lo probé con un `User` real y es válido, DRF ya lo maneja bien. Lo descarté.
  - No encontró nada sobre las **3 CVEs reales de DRF 3.17.2** (`pip-audit`, que sí corrí yo) ni sobre el **bug de nombre de URL duplicado** (`reverse('emotion-simulation')` apunta a la ruta equivocada) — ambos los encontré por mi cuenta, con herramientas más apropiadas para cada cosa (`pip-audit` para dependencias, `reverse()` real para el ruteo).
  - En resumen: como segunda opinión de lectura rápida, aportó una validación y un hallazgo nuevo real, al costo de una revisión manual mía de cada claim (que de todos modos iba a hacer). No lo usaría como única fuente de verdad, pero sí como complemento barato antes de delegarle cambios acotados en el plan de §6.
