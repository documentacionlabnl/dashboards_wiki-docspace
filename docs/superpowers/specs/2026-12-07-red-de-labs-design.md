# Red de Labs en el dashboard — diseño corto

**Fecha:** 2026-12-07 · **Estado:** aprobado e implementado en local (pendiente deploy)

## Intención
Mostrar en el dashboard el avance de documentación de los 16 laboratorios de la
Red de Labs (cada uno documenta su página wiki con la *Plantilla de Laboratorio*),
como una actividad propia y aislada de los proyectos ciudadanos de LABNL.

## Metas
- Una página `/red-de-labs/` con el avance de los 16 labs en los 10 rubros de la plantilla.
- Captura y verificación manual desde el admin de Django (igual que hoy).

## No-metas
- Scraper o evaluación automática (descartado por el usuario).
- DocSpaces para labs.

## Anti-metas (si pasa esto, falló aunque funcione)
- Que los labs aparezcan en Inicio, Wikis (listado de proyectos), DocSpaces o Vista global.
- Que los labs muevan cualquier total o porcentaje existente.

## Enfoques considerados
- **A. Tablas propias + página aparte** ← *elegido*. Aislamiento total: las vistas
  existentes no pueden ver los datos. No interfiere con la auto-creación de rubros
  de prototipo en `PrototipoAdmin.save_model`.
- B. Como `Actividad` dentro de `Proyecto`: obliga a filtrar en 4 vistas y a
  modificar la auto-creación de rubros. Frágil.
- C. Herramienta externa (Looker Studio / Tableau): segundo lugar a mantener,
  otra URL y otro estilo.

## Diseño
**Modelos nuevos** (app `diagnostico`, una migración):
- `Laboratorio`: nombre (único), país, ciudad, url_wiki, activo (bool).
- `EvaluacionLab`: laboratorio (FK), rubro (choices), status
  (Completa / Incompleta / Vacía), notas_mejora, verificado, updated_at.
  `unique_together = (laboratorio, rubro)`.

**Los 10 rubros** (orden canónico, en `ordering.py` como `RUBROS_LAB`):
Ficha · Sobre el Laboratorio · Actividades · Comunidades · Instalaciones ·
Equipamiento · Metodologías · Recursos · Equipo · Galería.

**Admin:** `LaboratorioAdmin` con inline de sus 10 rubros; al crear un lab se
auto-crean sus 10 rubros en "Vacía" (mismo patrón que prototipos).

**Carga inicial:** comando `cargar_red_labs` que crea los 16 labs listados en la
página wiki *Red de Labs* con sus 10 rubros en "Vacía" / no verificado. Idempotente.

**Página `/red-de-labs/`** (reutiliza `base.html` y el estilo actual; referencia
visual aprobada: `Desktop/2026/26_12_07_Mockup_Red_de_Labs/mockup_red_de_labs.html`):
1. Encabezado "Actividad · Red de Labs" con su propia fecha de última actualización
   y el texto: *"Avance de la documentación de los laboratorios pertenecientes a la Red de Labs."*
2. Lista de laboratorios (buscador, filtro por país, orden por avance). Cada lab:
   país, etiqueta "Con página" / "Sin página", barra y % de avance. Al desplegar:
   tabla de los 10 rubros (estado + notas de mejora) y botón a su wiki; si no tiene
   página, un aviso para crearla o corregir el enlace.
3. Al final, bloque desplegable **"Numeralia de la red"** (cerrado por defecto) con:
   KPIs (labs, con página wiki, avance promedio, rubros completos), barra apilada
   de estado de rubros y barras de avance por rubro.

**Estado "Sin página":** campo `tiene_pagina` (bool) en `Laboratorio`. Un lab sin
página cuenta 0 % y sus rubros como vacíos. (Hallazgo: 8 de 16 enlaces de la
galería de *Red de Labs* apuntan a páginas inexistentes; uno de ellos, Citilab,
sí tiene página con otro título — "Citilab - Cornellà".)

**Lista oficial de labs:** `data.csv` del Mapa Encuentro Iberoamericano (16 labs,
con país y ciudad). Difiere de la galería de la wiki: incluye FAB LAB Comunitario
(página "Labcomunitario") y Fundación Openlab Ecuador; no incluye Espacio Odisea LAB
ni la Red Ibérica. El equipo confirmó que Espacio Odisea LAB y la Red Ibérica sí
son parte de la Red: se agregan al comando, con la Red Ibérica **oculta**
(`activo=False`) "por lo pronto". Resultado: 17 visibles (9 con página, 8 sin
página) + 1 oculto.

**Navegación:** **sin** enlace en el menú. Se accede solo por URL directa
(`/red-de-labs/`), que el usuario acortará con bit.ly. Agregar el botón al menú
queda como paso futuro, cuando la documentación esté más nutrida.

## Decisiones tomadas por Claude (revisar)
- La "Última actualización" global del sitio **no** considera ediciones de labs;
  la página de la Red muestra la suya.
- Sin tarjeta en Inicio ni enlace en el menú (decisión del usuario).
- La búsqueda/filtro/orden de la lista se hace en el navegador (son 16 labs).
- Avance = rubros Completa / 10, igual para todos los labs.
- País y ciudad se capturan a mano en el admin (la carga inicial solo pone nombre y URL).

## Queda para el plan
Diseño visual fino de la página, textos, pruebas y pasos de deploy en PythonAnywhere.
