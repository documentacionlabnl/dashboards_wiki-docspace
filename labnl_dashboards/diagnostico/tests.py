from io import StringIO

from django.contrib.auth.models import User
from django.core.management import call_command
from django.test import TestCase
from django.urls import reverse

from .models import (
    Actividad, Proyecto, Prototipo, EvaluacionWiki,
    Laboratorio, EvaluacionLab,
)
from .ordering import RUBROS_LAB


def crear_lab(nombre="Lab Prueba", tiene_pagina=True, completas=0, pais="México"):
    lab = Laboratorio.objects.create(nombre=nombre, tiene_pagina=tiene_pagina, pais=pais)
    for i, rubro in enumerate(RUBROS_LAB):
        EvaluacionLab.objects.create(
            laboratorio=lab, rubro=rubro,
            status="Completa" if i < completas else "Vacía",
        )
    return lab


class AvanceLaboratorioTests(TestCase):
    def test_avance_es_rubros_completos_sobre_diez(self):
        self.assertEqual(crear_lab(completas=7).avance, 70)

    def test_lab_sin_pagina_cuenta_cero(self):
        lab = crear_lab(tiene_pagina=False, completas=5)
        self.assertEqual(lab.avance, 0)


class PaginaRedDeLabsTests(TestCase):
    def test_pagina_responde_y_muestra_labs(self):
        crear_lab("Lab A", completas=10)
        crear_lab("Lab B", tiene_pagina=False)
        r = self.client.get("/red-de-labs/")
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Lab A")
        self.assertContains(r, "Sin página")
        self.assertContains(r, "Numeralia de la red")
        self.assertEqual(r.context["total_labs"], 2)
        self.assertEqual(r.context["con_pagina"], 1)
        self.assertEqual(r.context["avance_promedio"], 50)
        # Los rubros del lab sin página cuentan como vacíos en la numeralia
        self.assertEqual(r.context["stats"], {"total": 20, "completas": 10, "incompletas": 0, "vacias": 10})

    def test_lab_inactivo_no_aparece(self):
        lab = crear_lab("Lab Oculto")
        lab.activo = False
        lab.save()
        r = self.client.get("/red-de-labs/")
        self.assertNotContains(r, "Lab Oculto")

    def test_sin_enlace_en_el_menu(self):
        r = self.client.get("/")
        self.assertNotContains(r, "/red-de-labs/")


class AislamientoTests(TestCase):
    """La Red de Labs no debe mover nada de Inicio, Wikis, DocSpaces ni Vista global."""

    def setUp(self):
        act = Actividad.objects.create(nombre="Comunidad")
        proy = Proyecto.objects.create(nombre="Proyecto X", actividad=act, status="Activo")
        proto = Prototipo.objects.create(nombre="Proto X", proyecto=proy)
        from django.utils import timezone
        EvaluacionWiki.objects.create(
            prototipo=proto, seccion="Prototipo", subseccion="Antecedentes",
            status_scraper="Completa", fecha_scraper=timezone.now(),
        )

    def _snapshot(self):
        claves = {
            "home": ["total_proyectos", "total_prototipos", "avance_wikis", "avance_docspaces"],
            "vista_global": ["total_proyectos", "total_prototipos", "avance_wikis",
                             "avance_docspaces", "stats_wikis", "actividades_data"],
        }
        snap = {}
        for vista, ks in claves.items():
            ctx = self.client.get(reverse(vista)).context
            snap[vista] = {k: ctx[k] for k in ks}
        snap["wikis"] = [d["proyecto"].nombre for d in self.client.get(reverse("wikis")).context["datos_proyectos"]]
        snap["actividades"] = list(Actividad.objects.values_list("nombre", flat=True))
        return snap

    def test_agregar_labs_no_cambia_las_otras_vistas(self):
        antes = self._snapshot()
        crear_lab("Lab 1", completas=10)
        crear_lab("Lab 2", completas=3)
        self.assertEqual(antes, self._snapshot())


class CargarRedLabsTests(TestCase):
    def test_carga_18_labs_con_10_rubros_y_es_idempotente(self):
        call_command("cargar_red_labs", stdout=StringIO())
        self.assertEqual(Laboratorio.objects.count(), 18)
        self.assertEqual(EvaluacionLab.objects.count(), 180)
        self.assertEqual(Laboratorio.objects.filter(tiene_pagina=False).count(), 8)
        # Red Ibérica se carga oculta: 17 visibles en el dashboard
        self.assertEqual(Laboratorio.objects.filter(activo=True).count(), 17)
        self.assertFalse(Laboratorio.objects.get(nombre__startswith="Red Ibérica").activo)

        # Una edición manual no se pisa al volver a correr el comando
        lab = Laboratorio.objects.get(nombre="Coboi Lab")
        lab.pais = "Catalunya"
        lab.save()
        call_command("cargar_red_labs", stdout=StringIO())
        self.assertEqual(Laboratorio.objects.count(), 18)
        self.assertEqual(EvaluacionLab.objects.count(), 180)
        self.assertEqual(Laboratorio.objects.get(nombre="Coboi Lab").pais, "Catalunya")


class AdminLaboratorioTests(TestCase):
    def test_crear_lab_desde_admin_genera_sus_10_rubros(self):
        User.objects.create_superuser("admin", "a@a.com", "pass")
        self.client.login(username="admin", password="pass")
        r = self.client.post(reverse("admin:diagnostico_laboratorio_add"), {
            "nombre": "Lab Nuevo", "pais": "Chile", "ciudad": "", "url_wiki": "",
            "tiene_pagina": "on", "activo": "on",
            "rubros-TOTAL_FORMS": "0", "rubros-INITIAL_FORMS": "0",
            "rubros-MIN_NUM_FORMS": "0", "rubros-MAX_NUM_FORMS": "1000",
        })
        self.assertEqual(r.status_code, 302, r.content[:2000])
        lab = Laboratorio.objects.get(nombre="Lab Nuevo")
        self.assertEqual(
            sorted(lab.rubros.values_list("rubro", flat=True)), sorted(RUBROS_LAB)
        )
