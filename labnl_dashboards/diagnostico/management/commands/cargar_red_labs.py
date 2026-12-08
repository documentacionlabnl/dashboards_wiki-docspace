"""
Carga inicial de los 18 laboratorios de la Red de Labs con sus 10 rubros en "Vacía".

Idempotente: solo crea lo que falta. NO sobrescribe datos que ya se hayan
editado desde el admin (país, estado de rubros, notas, etc.).

Uso:
    python manage.py cargar_red_labs
"""

from urllib.parse import quote

from django.core.management.base import BaseCommand

from diagnostico.models import Laboratorio, EvaluacionLab
from diagnostico.ordering import RUBROS_LAB

WIKI = "https://wiki.labnuevoleon.mx/index.php?title="

# (nombre en dashboard, título en la wiki, país, ciudad, tiene_pagina)
# Fuente de la lista, país y ciudad: data.csv del Mapa Encuentro Iberoamericano
# (Desktop/2026/26_01_15_Mapa Encuentro Iberoamericano). Títulos de wiki verificados
# contra wiki.labnuevoleon.mx (dic 2026). tiene_pagina=False → no se encontró página.
LABS = [
    ("Laboratório de Design Social da Cidade - LABDES-Cidade",
     "Laboratório de Design Social da Cidade - LABDES-Cidade", "Brasil", "São Luís, Maranhão", False),
    ("Escenarios LabCo – Laboratorios de Co-creación de BibloRed",
     "Escenarios LabCo – Laboratorios de Co-creación de BibloRed", "Colombia", "Bogotá", False),
    ("Centro Oaxaqueño de Innovación OAXIN",
     "Centro de Innovación Oaxaqueño OAXIN", "México", "Oaxaca de Juárez", True),
    ("FAB LAB Comunitario", "Labcomunitario", "Argentina", "Quilmes", True),
    ("Coboi Lab", "Coboi lab", "España", "Sant Boi de Llobregat", True),
    ("Medialab Tabakalera", "Medialab Tabakalera", "España", "Donostia / San Sebastián", True),
    ("Toda la Teoría del Universo", "Toda la Teoría del Universo", "Chile", "Concepción, Biobío", True),
    ("Fundación Openlab Ecuador (Openlab)",
     "Fundación Openlab Ecuador (Openlab)", "Ecuador", "Quito", False),
    ("LABNL Lab Cultural Ciudadano", "LABNL Lab Cultural Ciudadano (R)", "México", "Monterrey", True),
    ("Laboratorio del Procomún", "Lab Procomum", "Brasil", "São Paulo", True),
    ("Exploratorio", "Exploratorio Medellín", "Colombia", "Medellín", False),
    ("Nave Ágora: Lab de Innovación Cultural", "Nave Ágora", "Argentina", "Buenos Aires", False),
    ("LAINES: Laboratorio de Innovación Económica y Social", "LAINES", "México", "Puebla", False),
    ("Citilab-Cornellà", "Citilab - Cornellà", "España", "Barcelona", True),
    ("Red de Laboratorios Cívicos Urbanos",
     "Red de Laboratorios Cívicos Urbanos Aveiro", "Portugal", "Aveiro", False),
    ("Silo – Arte e Latitude Rural", "Silo Arte y Latitude Rural", "Brasil", "Rio de Janeiro", False),
    # No están en data.csv pero son parte de la Red (confirmado por el equipo, dic 2026)
    ("Espacio Odisea LAB", "Espacio Odisea LAB", "México", "Valle de Bravo", True),
    ("Red Ibérica de Laboratorios de Cultura Comunitaria y Ruralidad",
     "Red Ibérica de Laboratorios de Cultura Comunitaria y Ruralidad", "España / Portugal", "", True),
]

# Se cargan pero ocultos del dashboard ("por lo pronto", dic 2026).
# Para mostrarlos: admin → Laboratorio → marcar "Activo".
INACTIVOS = {"Red Ibérica de Laboratorios de Cultura Comunitaria y Ruralidad"}


def url_wiki(titulo):
    return WIKI + quote(titulo.replace(" ", "_"))


class Command(BaseCommand):
    help = "Crea los laboratorios de la Red de Labs y sus 10 rubros (solo lo que falte)"

    def handle(self, *args, **options):
        labs_nuevos = rubros_nuevos = 0

        for nombre, titulo, pais, ciudad, tiene_pagina in LABS:
            lab, creado = Laboratorio.objects.get_or_create(
                nombre=nombre,
                defaults={
                    "pais": pais,
                    "ciudad": ciudad,
                    "url_wiki": url_wiki(titulo),
                    "tiene_pagina": tiene_pagina,
                    "activo": nombre not in INACTIVOS,
                },
            )
            labs_nuevos += creado

            for rubro in RUBROS_LAB:
                _, r_creado = EvaluacionLab.objects.get_or_create(laboratorio=lab, rubro=rubro)
                rubros_nuevos += r_creado

            marca = "＋" if creado else "·"
            notas = ("" if tiene_pagina else "  (sin página)") + ("  (oculto)" if not lab.activo else "")
            self.stdout.write(f"  {marca} {nombre}{notas}")

        self.stdout.write(self.style.SUCCESS(
            f"\nListo: {labs_nuevos} laboratorios nuevos, {rubros_nuevos} rubros nuevos "
            f"({Laboratorio.objects.filter(activo=True).count()} visibles en el dashboard, "
            f"{Laboratorio.objects.count()} en total)."
        ))
