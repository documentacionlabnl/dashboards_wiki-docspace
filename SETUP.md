# Setup local — Dashboards LABNL 2.0

## Arrancar el servidor

> ⚠️ El entorno virtual debe estar activo antes de correr el servidor.

```bash
cd /Users/ricardoburnes/Desktop/2026/26_03_Dashboards_LABNL_2.0/labnl_dashboards
source venv/bin/activate
python3 manage.py runserver
```

El servidor queda en `http://127.0.0.1:8000/`

El prompt de la terminal cambia a `(venv)` cuando el entorno está activo. Si no aparece, activarlo primero.

---

## Primera vez (configuración del entorno virtual)

Solo se hace una vez:

```bash
cd /Users/ricardoburnes/Desktop/2026/26_03_Dashboards_LABNL_2.0/labnl_dashboards
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

---

## Páginas del portal

| URL | Vista |
|---|---|
| `http://127.0.0.1:8000/` | Home — acceso a Wikis y DocSpaces |
| `http://127.0.0.1:8000/wikis/` | Lista de proyectos con filtros y gráfica resumen |
| `http://127.0.0.1:8000/wikis/<id>/` | Detalle de un proyecto (acordeón por prototipo + gráfica) |
| `http://127.0.0.1:8000/docspaces/` | Lista de proyectos DocSpace con criterios expandibles |
| `http://127.0.0.1:8000/global/` | Vista global: métricas y gráficas de avance |
| `http://127.0.0.1:8000/red-de-labs/` | Red de Labs: avance de los labs en los 10 rubros de la *Plantilla de Laboratorio*. **Sin enlace en el menú** — acceso solo por URL directa. En producción: `https://bit.ly/redlabs_docu` |
| `http://127.0.0.1:8000/admin/` | Panel de administración (requiere superusuario) |

---

## Admin — primera vez

```bash
python3 manage.py createsuperuser
# Ingresa usuario, email (opcional) y contraseña
```

Luego entrar a `http://127.0.0.1:8000/admin/`

---

## Comandos de datos

### Importar todo desde cero

```bash
# 1. Importar datos históricos de wikis (CSV → DB)
python3 manage.py importar_historico

# 2. Importar evaluaciones de DocSpaces (CSV → DB)
python3 manage.py importar_docspaces

# 3. Si el scraper ya corrió y hay evaluaciones pendientes de aprobar
python3 manage.py verificar_pendientes
```

### Reimportar solo DocSpaces (sin borrar wikis)

```bash
python3 manage.py importar_docspaces --reset
```

### Reimportar todo desde cero (⚠️ borra todo)

```bash
python3 manage.py importar_historico --reset
python3 manage.py importar_docspaces --reset
```

### Correr el scraper de wikis

```bash
python3 manage.py evaluar_wikis
# Genera results/evaluacion_wikis.csv

python3 manage.py actualizar_desde_scraper
# Carga el CSV a la DB. Cambios quedan como pendientes de verificar.

python3 manage.py verificar_pendientes --dry-run
# Muestra cuántos cambios hay pendientes sin modificar nada

python3 manage.py verificar_pendientes
# Aprueba todos los cambios del scraper en lote
```

### Red de Labs

```bash
python3 manage.py cargar_red_labs
# Crea los 18 laboratorios de la Red con sus 10 rubros en "Vacía".
# Idempotente: solo crea lo que falta y NO pisa lo editado en el admin.
# Resultado esperado: "17 visibles en el dashboard, 18 en total" (Red Ibérica entra oculta).

python3 manage.py cargar_evaluaciones_labs
# Carga la primera evaluación de los rubros (hecha leyendo la wiki, dic 2026).
# Solo toca rubros que nadie ha guardado en el admin (updated_at vacío); todo entra sin verificar.
# Resultado esperado: "100 rubros cargados" la primera vez.
```

- Las calificaciones de la primera pasada viven en `diagnostico/management/commands/cargar_evaluaciones_labs.py` (una letra por rubro: C/I/V). A partir de ahí, la evaluación es **manual** desde el admin → *Laboratorios (Red de Labs)*: cada lab muestra sus 10 rubros (estado, verificado, notas).
- Lab nuevo → "Añadir" en el admin; sus 10 rubros se crean solos.
- Ocultar un lab sin borrarlo → desmarcar **Activo**. Lab sin página en la wiki → desmarcar **Tiene página en la wiki** (cuenta 0 %).
- La lista de labs vive en `diagnostico/management/commands/cargar_red_labs.py` (fuente: `data.csv` del Mapa Encuentro Iberoamericano).

---

## Archivos clave

| Archivo | Qué hace |
|---|---|
| `diagnostico/views.py` | Lógica de cada vista (filtros, cálculos de avance) |
| `diagnostico/models.py` | Modelos de datos (Proyecto, Prototipo, EvaluacionWiki, EvaluacionDocSpace; Red de Labs: Laboratorio, EvaluacionLab) |
| `diagnostico/ordering.py` | Orden canónico de secciones/subsecciones de la wiki. Fuente de verdad compartida entre `views.py` (dashboard público) y `admin.py` (inline de EvaluacionWiki en Prototipo). También `RUBROS_LAB`: los 10 rubros de la Red de Labs |
| `diagnostico/tests.py` | Tests (`python3 manage.py test diagnostico`): cálculo de avance de labs, aislamiento de la Red de Labs, comando de carga, admin |
| `templates/diagnostico/red_de_labs.html` | Página de la Red de Labs (lista de labs + numeralia desplegable) |
| `templates/diagnostico/base.html` | Layout base con nav, header y estilos globales |
| `templates/diagnostico/wikis.html` | Lista de proyectos con filtros |
| `templates/diagnostico/detalle_proyecto.html` | Acordeón de prototipos + gráfica por sección |
| `templates/diagnostico/docspaces.html` | Criterios expandibles por proyecto |
| `templates/diagnostico/global.html` | Métricas y gráficas de avance global |
| `Bases de datos 1.0/` | CSVs originales (fuente de verdad histórica) |

---

## Producción — PythonAnywhere

**URL:** `documentacionlabnl.pythonanywhere.com`

### Ciclo de desarrollo

1. Hacer cambios localmente y probar con `python3 manage.py runserver`
2. Commit y push:
   ```bash
   git add -A
   git commit -m "descripción del cambio"
   git push
   ```
   > **Push a GitHub:** el repo solo acepta push de la cuenta `documentacionlabnl` (la cuenta `gh` local, `chileguaxuco`, solo tiene lectura). Se usa un token fine-grained de `documentacionlabnl` (Contents: Read and write, solo este repo) guardado en el Llavero de macOS. Como `~/.gitconfig` fuerza el ayudante de `gh` para github.com, este repo tiene en `.git/config` un ajuste local para usar el Llavero:
   > ```bash
   > git config --local --replace-all credential.https://github.com.helper ""
   > git config --local --add credential.https://github.com.helper osxkeychain
   > ```
   > El token **vence ~8 mar 2027**. Si el push falla con *"Invalid username or token"*: crear otro token en github.com (sesión de `documentacionlabnl` → Settings → Developer settings → Fine-grained tokens) y pegarlo **una vez** cuando VS Code pida "Password" en la barra superior. Si el push parece colgado, es esa ventanita esperando.
3. En la Bash de PythonAnywhere:
   ```bash
   workon labnl
   cd ~/dashboards_wiki-docspace/labnl_dashboards
   git pull
   ```
4. Según lo que hayas cambiado:

| Cambié... | Comando extra en PythonAnywhere |
|---|---|
| Templates HTML | Ninguno |
| Views/URLs (Python) | Ninguno |
| CSS/JS/imágenes | `python manage.py collectstatic --noinput` |
| Models.py | `python manage.py migrate` |
| Red de Labs (primer deploy — **hecho el 8 dic 2026**; solo repetir en una base nueva) | `cp db.sqlite3 db.sqlite3.bak-AAAA-MM-DD` → `python manage.py migrate` → `python manage.py cargar_red_labs` → `python manage.py cargar_evaluaciones_labs` |

5. Ir a **Web** tab → click **Reload**

### Notas de producción

- **Django 5.2 LTS** (no 6.0) — PythonAnywhere free tier tiene Python 3.10
- **Virtualenv:** `workon labnl` para activar (usa `virtualenvwrapper`)
- **Variables de entorno:** archivo `.env` en el servidor (no en git)
- Si abres una nueva consola Bash, siempre ejecuta `workon labnl` primero
- Para crear superusuario en producción: `python manage.py createsuperuser`

---

## Notas de diseño

- **status_override** en `EvaluacionWiki`: guarda el status verificado manualmente desde el CSV. El scraper no lo sobreescribe — es la fuente de verdad. Si el scraper detecta un cambio, el dashboard sigue mostrando el status del CSV hasta que se re-verifique.
- **status_final_cache**: campo calculado = `status_override` si tiene valor, si no `status_scraper`. Es el que usa el dashboard para mostrar el avance.
- Las secciones de la wiki se muestran en el orden canónico definido en `views.py`: Prototipo → Aprendizajes → Desarrollo (no alfabético).
- La subsección "Continuidad" está excluida del cálculo y visualización.
- **Red de Labs** usa tablas propias (`Laboratorio`, `EvaluacionLab`) a propósito: así ninguna vista existente (Inicio, Wikis, DocSpaces, Global) puede contarla. No mezclar labs con `Proyecto`/`Prototipo`.
- **updated_at** en `EvaluacionLab`: igual que en wikis/DocSpaces, solo lo llena el admin al guardar. Alimenta el "Actualizado…" de la página de la Red **y** es la señal que usa `cargar_evaluaciones_labs` para no pisar un rubro editado a mano. Tras la carga inicial todos quedan en `NULL` (la fecha aparece al primer guardado en el admin).
- **updated_at** en `EvaluacionWiki` y `EvaluacionDocSpace`: fecha del último edit manual desde Django Admin. Alimenta el aviso "Actualizado…" en el header del portal (`base.html` vía `views.py::_contexto_base`, que calcula `Max("updated_at")` entre ambos modelos). **No se toca** en imports ni en el scraper — solo se actualiza cuando guardas desde el admin (directo, inline, o acción "Marcar como verificadas"). Arranca en `NULL` para todos los registros; el aviso aparece tras el primer edit manual.
