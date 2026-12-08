from django.contrib import admin
from django.utils import timezone
from django.db.models import Count, Q

from .models import (
    Actividad, Proyecto, Prototipo,
    EvaluacionWiki, EvaluacionDocSpace, ActualizacionDashboard,
    Laboratorio, EvaluacionLab,
)
from .ordering import (
    seccion_case, subseccion_case, SECCION_ORDER, SUBSECCION_ORDER,
    RUBROS_LAB, rubro_lab_case,
)


# ── Actividad ───────────────────────────────────────────────────────────────────

@admin.register(Actividad)
class ActividadAdmin(admin.ModelAdmin):
    list_display = ["nombre", "total_proyectos"]

    def total_proyectos(self, obj):
        return obj.proyectos.count()
    total_proyectos.short_description = "Proyectos"


# ── EvaluacionDocSpace inline (para ver desde Proyecto) ──────────────────────

class EvaluacionDocSpaceInline(admin.TabularInline):
    model = EvaluacionDocSpace
    fields = ["seccion", "status", "notas_mejora", "evaluado_por"]
    extra = 0


# ── Proyecto ────────────────────────────────────────────────────────────────────

@admin.register(Proyecto)
class ProyectoAdmin(admin.ModelAdmin):
    list_display = ["nombre", "actividad", "status", "año_inicio", "total_prototipos", "total_docspaces"]
    list_filter = ["actividad", "status", "año_inicio"]
    search_fields = ["nombre"]
    inlines = [EvaluacionDocSpaceInline]

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for obj in instances:
            if isinstance(obj, EvaluacionDocSpace):
                obj.updated_at = timezone.now()
            obj.save()
        for obj in formset.deleted_objects:
            obj.delete()
        formset.save_m2m()

    def total_prototipos(self, obj):
        return obj.prototipos.count()
    total_prototipos.short_description = "Prototipos"

    def total_docspaces(self, obj):
        return obj.docspaces.count()
    total_docspaces.short_description = "DocSpaces"


# ── EvaluacionWiki inline (para ver desde Prototipo) ───────────────────────────

class EvaluacionWikiInline(admin.TabularInline):
    model = EvaluacionWiki
    fields = [
        "seccion", "subseccion",
        "status_scraper", "contenido_chars",
        "verificado", "status_override", "notas_mejora",
    ]
    readonly_fields = ["seccion", "subseccion", "status_scraper", "contenido_chars"]
    extra = 0

    def get_queryset(self, request):
        return (
            super().get_queryset(request)
            .annotate(_sec=seccion_case(), _sub=subseccion_case())
            .order_by("_sec", "_sub")
        )


# ── Prototipo ───────────────────────────────────────────────────────────────────

@admin.register(Prototipo)
class PrototipoAdmin(admin.ModelAdmin):
    list_display = [
        "nombre", "proyecto", "avance_verificado_pct",
        "pendientes_verificacion", "url_wiki",
    ]
    list_filter = ["proyecto__actividad", "proyecto__status"]
    search_fields = ["nombre", "proyecto__nombre"]
    inlines = [EvaluacionWikiInline]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change:
            ahora = timezone.now()
            EvaluacionWiki.objects.bulk_create([
                EvaluacionWiki(
                    prototipo=obj,
                    seccion=seccion,
                    subseccion=subseccion,
                    status_scraper="Vacía",
                    contenido_chars=0,
                    fecha_scraper=ahora,
                )
                for seccion in SECCION_ORDER
                for subseccion in SUBSECCION_ORDER.get(seccion, [])
            ])

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for obj in instances:
            if isinstance(obj, EvaluacionWiki):
                obj.updated_at = timezone.now()
            obj.save()
        for obj in formset.deleted_objects:
            obj.delete()
        formset.save_m2m()

    def avance_verificado_pct(self, obj):
        avance = obj.avance_verificado
        return f"{avance}%" if avance is not None else "—"
    avance_verificado_pct.short_description = "Avance verificado"

    def pendientes_verificacion(self, obj):
        n = obj.evaluaciones.filter(verificado=False).count()
        return f"⚠️ {n}" if n > 0 else "✓"
    pendientes_verificacion.short_description = "Pendientes"


# ── EvaluacionWiki (vista directa con filtros de verificación) ──────────────────

@admin.action(description="Marcar seleccionadas como verificadas")
def verificar_evaluaciones(modeladmin, request, queryset):
    ahora = timezone.now()
    queryset.update(verificado=True, fecha_verificacion=ahora, updated_at=ahora)
    # Recalcular status_final_cache
    for ev in queryset:
        ev.save()


@admin.register(EvaluacionWiki)
class EvaluacionWikiAdmin(admin.ModelAdmin):
    list_display = [
        "prototipo", "seccion", "subseccion",
        "status_scraper", "status_override", "status_final_cache",
        "verificado", "notas_mejora_corta",
    ]
    list_filter = [
        "verificado", "status_scraper", "seccion",
        "prototipo__proyecto__actividad",
    ]
    search_fields = ["prototipo__nombre", "prototipo__proyecto__nombre", "notas_mejora"]
    readonly_fields = ["status_scraper", "contenido_chars", "fecha_scraper", "status_final_cache"]
    fields = [
        "prototipo", "seccion", "subseccion",
        "status_scraper", "contenido_chars", "fecha_scraper",
        "verificado", "status_override", "notas_mejora", "fecha_verificacion",
        "status_final_cache",
    ]
    actions = [verificar_evaluaciones]

    def save_model(self, request, obj, form, change):
        obj.updated_at = timezone.now()
        super().save_model(request, obj, form, change)

    def notas_mejora_corta(self, obj):
        return obj.notas_mejora[:60] + "…" if len(obj.notas_mejora) > 60 else obj.notas_mejora
    notas_mejora_corta.short_description = "Notas"

    def get_queryset(self, request):
        # Por defecto mostrar primero las no verificadas
        return super().get_queryset(request).select_related(
            "prototipo", "prototipo__proyecto"
        ).order_by("verificado", "prototipo__nombre", "seccion", "subseccion")


# ── EvaluacionDocSpace ──────────────────────────────────────────────────────────

@admin.register(EvaluacionDocSpace)
class EvaluacionDocSpaceAdmin(admin.ModelAdmin):
    list_display = ["proyecto", "seccion", "status", "evaluado_por", "fecha_evaluacion"]
    list_filter = ["status", "seccion", "proyecto__actividad"]
    search_fields = ["proyecto__nombre", "notas_mejora"]

    def save_model(self, request, obj, form, change):
        obj.updated_at = timezone.now()
        super().save_model(request, obj, form, change)


# ── ActualizacionDashboard ──────────────────────────────────────────────────────

@admin.register(ActualizacionDashboard)
class ActualizacionDashboardAdmin(admin.ModelAdmin):
    list_display = [
        "fecha", "prototipos_evaluados",
        "cambios_detectados", "cambios_verificados", "notas",
    ]
    readonly_fields = ["fecha"]


# ── Red de Labs ──────────────────────────────────────────────────────────────────

class EvaluacionLabInline(admin.TabularInline):
    model = EvaluacionLab
    fields = ["rubro", "status", "verificado", "notas_mejora"]
    readonly_fields = ["rubro"]
    extra = 0
    can_delete = False

    def get_queryset(self, request):
        return super().get_queryset(request).annotate(_orden=rubro_lab_case()).order_by("_orden")

    def has_add_permission(self, request, obj=None):
        # Los 10 rubros se crean solos al dar de alta el laboratorio
        return False


@admin.register(Laboratorio)
class LaboratorioAdmin(admin.ModelAdmin):
    list_display = ["nombre", "pais", "tiene_pagina", "activo", "avance_pct", "pendientes_verificacion"]
    list_filter = ["tiene_pagina", "activo", "pais"]
    search_fields = ["nombre", "pais", "ciudad"]
    inlines = [EvaluacionLabInline]

    def save_model(self, request, obj, form, change):
        super().save_model(request, obj, form, change)
        if not change:
            EvaluacionLab.objects.bulk_create([
                EvaluacionLab(laboratorio=obj, rubro=rubro) for rubro in RUBROS_LAB
            ])

    def save_formset(self, request, form, formset, change):
        instances = formset.save(commit=False)
        for obj in instances:
            if isinstance(obj, EvaluacionLab):
                obj.updated_at = timezone.now()
            obj.save()
        formset.save_m2m()

    def avance_pct(self, obj):
        return f"{obj.avance}%"
    avance_pct.short_description = "Avance"

    def pendientes_verificacion(self, obj):
        n = obj.rubros.filter(verificado=False).count()
        return f"⚠️ {n}" if n > 0 else "✓"
    pendientes_verificacion.short_description = "Pendientes"
