from django.contrib import admin

from .models import OrdemServico, OsChecklistResposta, OsCustoExtraUso, OsMaterialUso, OsServicoExtraUso


class OsMaterialUsoInline(admin.TabularInline):
    """Permite excluir um item lançado errado (ex.: técnico deu baixa na OS
    errada) sem precisar excluir a OS inteira. Os valores continuam somente
    leitura - só a exclusão da linha é permitida."""

    model = OsMaterialUso
    extra = 0
    fields = ("material", "quantidade")
    can_delete = True
    verbose_name_plural = "Materiais usados (registrados pelo técnico)"

    def has_add_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return self.fields


class OsCustoExtraUsoInline(admin.TabularInline):
    """Permite excluir um item lançado errado (ex.: técnico deu baixa na OS
    errada) sem precisar excluir a OS inteira. Os valores continuam somente
    leitura - só a exclusão da linha é permitida."""

    model = OsCustoExtraUso
    extra = 0
    fields = ("custo", "quantidade", "marcado", "texto", "qtd_fotos", "arquivo_pdf", "valor_manual")
    readonly_fields = ("custo", "quantidade", "marcado", "texto", "qtd_fotos")
    can_delete = True
    verbose_name_plural = "Custos extras usados (registrados pelo técnico)"

    def has_add_permission(self, request, obj=None):
        return False

    def qtd_fotos(self, obj):
        return obj.fotos.count()

    qtd_fotos.short_description = "Fotos"


class OsServicoExtraUsoInline(admin.TabularInline):
    """Permite excluir um item lançado errado (ex.: técnico deu baixa na OS
    errada) sem precisar excluir a OS inteira. Os valores continuam somente
    leitura - só a exclusão da linha é permitida."""

    model = OsServicoExtraUso
    extra = 0
    fields = ("servico", "quantidade", "marcado", "texto", "qtd_fotos", "arquivo_pdf", "valor_manual")
    readonly_fields = ("servico", "quantidade", "marcado", "texto", "qtd_fotos")
    can_delete = True
    verbose_name_plural = "Serviços extras usados (registrados pelo técnico)"

    def has_add_permission(self, request, obj=None):
        return False

    def qtd_fotos(self, obj):
        return obj.fotos.count()

    qtd_fotos.short_description = "Fotos"


class OsChecklistRespostaInline(admin.TabularInline):
    """Somente leitura: mostra o que o técnico já respondeu. O checklist certo
    para o tipo da OS é puxado automaticamente na tela do técnico, sem precisar
    escolher itens manualmente aqui."""

    model = OsChecklistResposta
    extra = 0
    fields = ("item", "marcado", "texto", "foto", "observacao")
    can_delete = False
    verbose_name_plural = "Respostas do checklist preenchidas pelo técnico"

    def has_add_permission(self, request, obj=None):
        return False

    def get_readonly_fields(self, request, obj=None):
        return self.fields


@admin.register(OrdemServico)
class OrdemServicoAdmin(admin.ModelAdmin):
    list_display = ("id", "cliente", "tipo", "tecnico", "status", "criado_por", "data_agendada", "data_conclusao")
    list_filter = ("status", "tipo", "tecnico", "criado_por")
    search_fields = ("cliente__nome",)
    date_hierarchy = "data_agendada"
    readonly_fields = ("criado_por", "data_conclusao", "pdf_file")
    fieldsets = (
        (None, {"fields": ("cliente", "tipo", "servico", "tecnico", "status", "data_agendada", "observacoes")}),
        ("Anexos (PDF)", {"fields": ("documento_pdf_1", "documento_pdf_2")}),
        (
            "Conteúdo do relatório (PDF)",
            {
                "fields": (
                    "status_pill_text",
                    "cover_footnote",
                    "narrativa_paragrafos",
                    "resumo_tecnico_bullets",
                    "descricao_recibo",
                )
            },
        ),
        ("Conclusão", {"fields": ("criado_por", "data_conclusao", "pdf_file")}),
        ("Medição", {"fields": ("data_referencia_medicao",)}),
        (
            "Precificação (admin)",
            {
                "fields": ("valor_servico_manual", "valor_total_manual"),
                "description": "Só o administrativo edita isto. \"Valor manual do serviço\" substitui "
                "só o serviço (vistoria fixa, instalação por módulo, ou serviço de manutenção "
                "escolhido). \"Valor TOTAL manual\" substitui o valor final inteiro que vai pra "
                "medição - serviço + materiais + custos extras + serviços extras juntos - útil pra "
                "corrigir um erro rápido ou aplicar um desconto sem mexer em cada item.",
            },
        ),
    )

    def get_inlines(self, request, obj):
        if obj is None:
            return []
        inlines = [OsChecklistRespostaInline, OsCustoExtraUsoInline, OsServicoExtraUsoInline]
        if obj.tipo == "MANUTENCAO" or (obj.tipo == "INSTALACAO" and obj.cliente.precisa_material_ca):
            inlines.append(OsMaterialUsoInline)
        return inlines

    def save_model(self, request, obj, form, change):
        if not change:
            obj.criado_por = request.user
        super().save_model(request, obj, form, change)
