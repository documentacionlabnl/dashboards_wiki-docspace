"""
Carga la primera evaluación de los 10 rubros de cada lab de la Red de Labs.

Primera pasada hecha leyendo las páginas de wiki.labnuevoleon.mx el 8 dic 2026,
con el criterio acordado:
  Completa   → tiene contenido propio del lab, aunque sea breve.
  Incompleta → está el título, pero conserva el texto de ejemplo de la plantilla
               o tiene apenas una línea genérica.
  Vacía      → el rubro no existe en la página o está sin contenido.
Si un rubro tiene contenido propio pero le quedan restos de la plantilla, cuenta
como Completa y los restos se anotan en la nota de mejora.

NO pisa lo editado en el admin: solo toca rubros con updated_at vacío (el admin
lo llena cada vez que alguien guarda). Todo entra con verificado = False.
Labs sin página en la wiki no se tocan (cuentan 0 % por diseño).

Uso (después de cargar_red_labs):
    python manage.py cargar_evaluaciones_labs
"""

from django.core.management.base import BaseCommand

from diagnostico.models import EvaluacionLab, Laboratorio
from diagnostico.ordering import RUBROS_LAB

# Una letra por rubro, en el orden de RUBROS_LAB:
#   Ficha · Sobre · Actividades · Comunidades · Instalaciones · Equipamiento ·
#   Metodologías · Recursos · Equipo · Galería
# C = Completa · I = Incompleta · V = Vacía
EVALUACIONES = {
    #                                         FSACIEMRQG
    "Centro Oaxaqueño de Innovación OAXIN":  "VCIIIIIIIV",
    "FAB LAB Comunitario":                   "VCCCCCCCCV",
    "Coboi Lab":                             "VCCCCVCCCV",
    "Medialab Tabakalera":                   "VCCCCCCCCC",
    "Toda la Teoría del Universo":           "VCCCVVVCCC",
    "LABNL Lab Cultural Ciudadano":          "CCCCCVCCCC",
    "Laboratorio del Procomún":              "VCCCCCCCIV",
    "Citilab-Cornellà":                      "CCCCCIIIII",
    "Espacio Odisea LAB":                    "CCIIIIIIII",
    "Red Ibérica de Laboratorios de Cultura Comunitaria y Ruralidad": "VCVVVVVVVV",
}

ESTADO = {"C": "Completa", "I": "Incompleta", "V": "Vacía"}

NOTA_GENERICA = {
    "I": "Tiene el título pero aún conserva texto de ejemplo de la plantilla.",
    "V": "La sección no existe en la página o está sin contenido.",
    "C": "",
}

FICHA_FALTA = "Agregar la ficha del laboratorio ({{Ficha:Labs}}) con país, ciudad y sitio web."
GALERIA_VACIA = "La sección Galería no tiene fotos del laboratorio."

# Notas específicas: reemplazan a la genérica de ese rubro.
NOTAS = {
    "Centro Oaxaqueño de Innovación OAXIN": {
        "Ficha": FICHA_FALTA,
        "Galería": GALERIA_VACIA,
    },
    "FAB LAB Comunitario": {
        "Ficha": FICHA_FALTA,
        "Sobre el Laboratorio": "Los títulos de sección están como texto en negritas y no como "
                                "encabezados (== Título ==); por eso no aparecen en el índice.",
        "Galería": GALERIA_VACIA,
    },
    "Coboi Lab": {
        "Ficha": FICHA_FALTA,
        "Equipamiento": "No hay subsección de Equipamiento (solo Instalaciones).",
        "Recursos": "Borrar el texto de instrucciones de la plantilla. Anexo_1 y Anexo_2 enlazan "
                    "a las páginas de ejemplo «Publicación 2» y «Manual de metodologías».",
        "Equipo": "Borrar el texto de instrucciones de la plantilla que quedó arriba de la tabla.",
        "Galería": GALERIA_VACIA,
    },
    "Medialab Tabakalera": {
        "Ficha": FICHA_FALTA,
    },
    "Toda la Teoría del Universo": {
        "Ficha": FICHA_FALTA,
        "Instalaciones": "No existe la sección Espacios y equipamiento.",
        "Equipamiento": "No existe la sección Espacios y equipamiento.",
        "Metodologías": "No existe la sección Metodologías.",
        "Equipo": "Los nombres de Susana Chau y Victoria Rivas enlazan a la página de ejemplo "
                  "«Comunidad 1».",
    },
    "LABNL Lab Cultural Ciudadano": {
        "Equipamiento": "No hay subsección de Equipamiento; el equipo (cómputo, FABLAB) solo se "
                        "menciona dentro de Instalaciones.",
    },
    "Laboratorio del Procomún": {
        "Ficha": FICHA_FALTA,
        "Equipo": "Solo menciona «Equipo Procomum»; agregar nombres y roles de las personas.",
        "Galería": GALERIA_VACIA,
    },
    "Citilab-Cornellà": {
        "Sobre el Laboratorio": "Borrar la frase de instrucciones de la plantilla que quedó al inicio.",
        "Actividades": "Completar descripción y periodo de Col·laboratori local y Laborlab, "
                       "y el periodo de Edulab y Compra pública innovadora.",
        "Comunidades": "Completar el estado de las tres comunidades y la descripción de "
                       "Seniorlab - Civerminervas.",
        "Galería": "Solo tiene la imagen de ejemplo de la plantilla.",
    },
    "Espacio Odisea LAB": {
        "Ficha": "La ficha está duplicada: hay una vacía al inicio y la completa más abajo; "
                 "dejar solo la completa al inicio.",
        "Galería": "Conserva la imagen de ejemplo de la plantilla y fotos que no son del "
                   "laboratorio (bibliotecas de otros países).",
    },
    "Red Ibérica de Laboratorios de Cultura Comunitaria y Ruralidad": {
        "Ficha": "La página no usa la Plantilla de Laboratorio: solo tiene la descripción de la "
                 "red y una tabla de labs sin llenar.",
    },
}


class Command(BaseCommand):
    help = "Carga la primera evaluación de los rubros de la Red de Labs (sin pisar el admin)"

    def handle(self, *args, **options):
        actualizados = respetados = 0

        for nombre, codigos in EVALUACIONES.items():
            assert len(codigos) == len(RUBROS_LAB), f"{nombre}: se esperaban 10 letras"
            try:
                lab = Laboratorio.objects.get(nombre=nombre)
            except Laboratorio.DoesNotExist:
                self.stdout.write(self.style.WARNING(f"  ? {nombre}: no existe, corre cargar_red_labs"))
                continue

            for rubro, codigo in zip(RUBROS_LAB, codigos):
                ev = EvaluacionLab.objects.get(laboratorio=lab, rubro=rubro)
                if ev.updated_at is not None:  # editado en el admin → no se toca
                    respetados += 1
                    continue
                ev.status = ESTADO[codigo]
                ev.notas_mejora = NOTAS.get(nombre, {}).get(rubro, NOTA_GENERICA[codigo])
                ev.save(update_fields=["status", "notas_mejora"])
                actualizados += 1

            self.stdout.write(f"  · {nombre}: {lab.avance} %")

        self.stdout.write(self.style.SUCCESS(
            f"\nListo: {actualizados} rubros cargados, {respetados} respetados "
            f"(ya editados en el admin)."
        ))
