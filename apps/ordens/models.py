from django.conf import settings
from django.core.validators import FileExtensionValidator
from django.db import models

from apps.checklists.models import ChecklistItem, ChecklistTemplate, TipoOS
from apps.clientes.models import Cliente


class StatusOS(models.TextChoices):
    ABERTA = "ABERTA", "Aberta"
    EM_ANDAMENTO = "EM_ANDAMENTO", "Em andamento"
    CONCLUIDA = "CONCLUIDA", "Concluída"


class StatusPill(models.TextChoices):
    FINALIZADA = "FINALIZADA", "Finalizada"
    PENDENTE = "PENDENTE", "Pendente"
    CANCELADA = "CANCELADA", "Cancelada"


class OrdemServico(models.Model):
    cliente = models.ForeignKey(Cliente, on_delete=models.PROTECT, related_name="ordens_servico")
    tipo = models.CharField("Tipo de OS", max_length=12, choices=TipoOS.choices)
    servico = models.ForeignKey(
        "financas.ServicoCatalogo",
        on_delete=models.PROTECT,
        null=True,
        blank=True,
        related_name="ordens",
        verbose_name="Serviço",
        help_text="Serviço escolhido (hoje, só manutenção) - define o valor automático cobrado ao "
        "concluir a OS. Deixe em branco se o valor vai ser lançado como custo extra na hora.",
    )
    tecnico = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.PROTECT,
        related_name="ordens_atribuidas",
        limit_choices_to={"role": "tecnico"},
        verbose_name="Técnico responsável",
    )
    status = models.CharField("Status", max_length=15, choices=StatusOS.choices, default=StatusOS.ABERTA)
    criado_por = models.ForeignKey(
        settings.AUTH_USER_MODEL,
        on_delete=models.SET_NULL,
        related_name="ordens_criadas",
        null=True,
        blank=True,
        verbose_name="Criado por",
    )
    data_agendada = models.DateField("Data agendada")
    data_conclusao = models.DateTimeField("Data de conclusão", null=True, blank=True)
    observacoes = models.TextField("Observações internas", blank=True)
    data_referencia_medicao = models.DateField(
        "Data de referência da medição (admin)", null=True, blank=True,
        help_text="Preenchido só pelo administrativo, quando essa OS específica precisa entrar "
        "em outra semana de fechamento além da semana da data agendada. Deixe em branco no uso normal.",
    )
    documento_pdf_1 = models.FileField(
        "Projeto (PDF)", upload_to="os_documentos/", null=True, blank=True,
        validators=[FileExtensionValidator(allowed_extensions=["pdf"])],
    )
    documento_pdf_2 = models.FileField(
        "Vistoria (PDF)", upload_to="os_documentos/", null=True, blank=True,
        validators=[FileExtensionValidator(allowed_extensions=["pdf"])],
    )

    # Campos usados na geração do PDF (spec "editable_fields_for_new_client")
    status_pill_text = models.CharField(
        "Selo de status (PDF)", max_length=60, blank=True, choices=StatusPill.choices,
        help_text="Finalizada, pendente ou cancelada.",
    )
    cover_footnote = models.CharField(
        "Rodapé da capa (PDF)", max_length=200, blank=True,
        help_text="Frase curta em itálico resumindo o resultado",
    )
    narrativa_paragrafos = models.TextField(
        "Narrativa (PDF)", blank=True,
        help_text="2 a 3 parágrafos, separados por linha em branco",
    )
    resumo_tecnico_bullets = models.TextField(
        "Resumo técnico (PDF)", blank=True,
        help_text="Um item por linha. Se deixado em branco, é pré-preenchido com os itens do checklist marcados.",
    )
    descricao_recibo = models.TextField(
        "Descrição do serviço (recibo)", blank=True,
        help_text=(
            "Usada no recibo do cliente. Ex.: Serviço de instalação de sistema fotovoltaico "
            "conectado à rede com fornecimento de material."
        ),
    )
    pdf_file = models.FileField("PDF gerado", upload_to="relatorios_os/", null=True, blank=True)

    valor_servico_manual = models.DecimalField(
        "Valor manual do serviço (admin)", max_digits=10, decimal_places=2, null=True, blank=True,
        help_text="Preenchido só pelo administrativo, nunca pelo líder/técnico. Substitui, só nesta "
        "OS específica, o valor automático do serviço (vistoria fixa, instalação por módulo, ou "
        "serviço de manutenção escolhido). Deixe em branco no uso normal.",
    )
    valor_total_manual = models.DecimalField(
        "Valor TOTAL manual (admin)", max_digits=10, decimal_places=2, null=True, blank=True,
        help_text="Preenchido só pelo administrativo. Substitui, só nesta OS específica, o valor "
        "TOTAL que vai pra medição - serviço + materiais + custos extras + serviços extras juntos, "
        "não só o serviço. Use pra corrigir rápido um valor lançado errado ou aplicar um desconto no "
        "total final, sem precisar mexer em cada item lançado pelo técnico. Deixe em branco no uso "
        "normal (o valor continua sendo a soma de cada item, como sempre foi).",
    )

    criado_em = models.DateTimeField("Criado em", auto_now_add=True)

    class Meta:
        verbose_name = "Ordem de Serviço"
        verbose_name_plural = "Ordens de Serviço"
        ordering = ["-criado_em"]

    def __str__(self):
        return f"OS #{self.pk} - {self.cliente.nome} ({self.get_tipo_display()})"

    def get_checklist_template(self):
        return ChecklistTemplate.objects.filter(tipo=self.tipo).prefetch_related("itens").first()

    @property
    def titulo_pdf(self):
        return {
            TipoOS.INSTALACAO: "RELATÓRIO FOTOGRÁFICO DE INSTALAÇÃO FOTOVOLTAICA",
            TipoOS.VISTORIA: "RELATÓRIO FOTOGRÁFICO DE VISTORIA TÉCNICA",
            TipoOS.MANUTENCAO: "RELATÓRIO FOTOGRÁFICO DE MANUTENÇÃO",
        }[self.tipo]

    @property
    def status_page_titulo_pdf(self):
        return {
            TipoOS.INSTALACAO: "Status da Instalação",
            TipoOS.VISTORIA: "Status da Vistoria",
            TipoOS.MANUTENCAO: "Status da Manutenção",
        }[self.tipo]

    @property
    def photo_header_line1_pdf(self):
        return {
            TipoOS.INSTALACAO: "Relatório Fotográfico de Instalação",
            TipoOS.VISTORIA: "Relatório Fotográfico de Vistoria",
            TipoOS.MANUTENCAO: "Relatório Fotográfico de Manutenção",
        }[self.tipo]


class OsChecklistResposta(models.Model):
    os = models.ForeignKey(OrdemServico, on_delete=models.CASCADE, related_name="respostas_checklist")
    item = models.ForeignKey(ChecklistItem, on_delete=models.CASCADE, related_name="respostas")
    marcado = models.BooleanField("Marcado", default=False)
    texto = models.TextField("Resposta em texto", blank=True)
    foto = models.ImageField("Foto da resposta", upload_to="checklist_fotos/", null=True, blank=True)
    observacao = models.CharField("Observação", max_length=255, blank=True)

    class Meta:
        verbose_name = "Resposta de checklist"
        verbose_name_plural = "Respostas de checklist"
        unique_together = ("os", "item")
        ordering = ["item__ordem"]

    def respondido(self):
        tipo = self.item.tipo_campo
        if tipo == "TEXTO":
            return bool(self.texto.strip())
        if tipo == "FOTO":
            return bool(self.foto)
        return self.marcado

    def __str__(self):
        return f"{self.item.descricao} - {'OK' if self.respondido() else 'pendente'}"


class OsFoto(models.Model):
    os = models.ForeignKey(OrdemServico, on_delete=models.CASCADE, related_name="fotos")
    imagem = models.ImageField("Foto", upload_to="ordens_fotos/")
    titulo_secao = models.CharField("Título da seção", max_length=150)
    legenda = models.TextField("Legenda técnica", blank=True)
    ordem = models.PositiveIntegerField("Ordem", default=0)
    criado_em = models.DateTimeField("Enviada em", auto_now_add=True)

    class Meta:
        verbose_name = "Foto da OS"
        verbose_name_plural = "Fotos da OS"
        ordering = ["ordem", "criado_em"]

    def __str__(self):
        return f"{self.titulo_secao} (OS #{self.os_id})"


class OsMaterialUso(models.Model):
    os = models.ForeignKey(OrdemServico, on_delete=models.CASCADE, related_name="materiais_usados")
    material = models.ForeignKey(
        "financas.MaterialCatalogo", on_delete=models.PROTECT, related_name="usos"
    )
    quantidade = models.PositiveIntegerField("Quantidade", default=1)
    criado_em = models.DateTimeField("Registrado em", auto_now_add=True)

    class Meta:
        verbose_name = "Material usado na OS"
        verbose_name_plural = "Materiais usados na OS"

    def subtotal(self):
        return self.quantidade * self.material.valor

    def __str__(self):
        return f"{self.quantidade}x {self.material.nome} (OS #{self.os_id})"


class OsCustoExtraUso(models.Model):
    os = models.ForeignKey(OrdemServico, on_delete=models.CASCADE, related_name="custos_extras")
    custo = models.ForeignKey(
        "financas.CustoExtraCatalogo", on_delete=models.PROTECT, related_name="usos"
    )
    quantidade = models.PositiveIntegerField("Quantidade", default=1)
    marcado = models.BooleanField("Marcado", default=False)
    texto = models.TextField("Texto", blank=True)
    valor_manual = models.DecimalField(
        "Valor manual (substitui o cálculo)", max_digits=10, decimal_places=2, null=True, blank=True,
        help_text="Preencha só para sobrescrever, nesta OS específica, o valor que seria calculado "
        "automaticamente. Deixe em branco para usar o cálculo normal.",
    )
    arquivo_pdf = models.FileField(
        "Arquivo (PDF)", upload_to="custos_extra_arquivos/", null=True, blank=True,
        validators=[FileExtensionValidator(allowed_extensions=["pdf"])],
    )
    criado_em = models.DateTimeField("Registrado em", auto_now_add=True)

    class Meta:
        verbose_name = "Custo extra usado na OS"
        verbose_name_plural = "Custos extras usados na OS"
        unique_together = ("os", "custo")

    def subtotal(self):
        if self.valor_manual is not None:
            return self.valor_manual
        if self.custo.area_por_placa:
            # Custos por m² sempre usam a quantidade de módulos atual do cliente,
            # nunca o número salvo aqui - assim não fica desatualizado se o
            # cadastro do cliente mudar depois que o custo foi registrado.
            quantidade = self.os.cliente.quantidade_modulos
            return quantidade * self.custo.area_por_placa * self.custo.valor
        return self.quantidade * self.custo.valor

    def respondido(self):
        tipo = self.custo.tipo_campo
        if tipo == "TEXTO":
            return bool(self.texto.strip())
        if tipo == "FOTO":
            return self.fotos.exists()
        if tipo == "ARQUIVO_PDF":
            return bool(self.arquivo_pdf)
        if tipo == "FOTO_TEXTO":
            return self.fotos.exists() or bool(self.texto.strip())
        return self.marcado

    def __str__(self):
        return f"{self.custo.nome} (OS #{self.os_id})"


class OsCustoExtraFoto(models.Model):
    uso = models.ForeignKey(OsCustoExtraUso, on_delete=models.CASCADE, related_name="fotos")
    foto = models.ImageField("Foto", upload_to="custos_extra_fotos/")
    criado_em = models.DateTimeField("Enviada em", auto_now_add=True)

    class Meta:
        verbose_name = "Foto de custo extra"
        verbose_name_plural = "Fotos de custo extra"
        ordering = ["criado_em"]

    def __str__(self):
        return f"Foto de {self.uso.custo.nome}"


class OsServicoExtraUso(models.Model):
    """Um serviço de manutenção lançado na baixa - igual custo extra, dá pra
    lançar quantos quiser na mesma OS (ex.: remover placas + reinstalação),
    cada um com sua própria quantidade. Diferente de custo por m², a
    quantidade aqui é a que o técnico digitou (não recalculada a partir do
    total de módulos do cliente) - o atendimento pode ter envolvido só
    parte das placas do cliente."""

    os = models.ForeignKey(OrdemServico, on_delete=models.CASCADE, related_name="servicos_extras")
    servico = models.ForeignKey(
        "financas.ServicoCatalogo", on_delete=models.PROTECT, related_name="usos"
    )
    quantidade = models.PositiveIntegerField("Quantidade", default=1)
    marcado = models.BooleanField("Marcado", default=False)
    texto = models.TextField("Texto", blank=True)
    valor_manual = models.DecimalField(
        "Valor manual (substitui o cálculo)", max_digits=10, decimal_places=2, null=True, blank=True,
        help_text="Preencha só para sobrescrever, nesta OS específica, o valor que seria calculado "
        "automaticamente. Deixe em branco para usar o cálculo normal.",
    )
    arquivo_pdf = models.FileField(
        "Arquivo (PDF)", upload_to="servicos_extra_arquivos/", null=True, blank=True,
        validators=[FileExtensionValidator(allowed_extensions=["pdf"])],
    )
    criado_em = models.DateTimeField("Registrado em", auto_now_add=True)

    class Meta:
        verbose_name = "Serviço extra usado na OS"
        verbose_name_plural = "Serviços extras usados na OS"
        unique_together = ("os", "servico")

    def subtotal(self):
        if self.valor_manual is not None:
            return self.valor_manual
        return self.quantidade * self.servico.valor

    def respondido(self):
        tipo = self.servico.tipo_campo
        if tipo == "TEXTO":
            return bool(self.texto.strip())
        if tipo == "FOTO":
            return self.fotos.exists()
        if tipo == "ARQUIVO_PDF":
            return bool(self.arquivo_pdf)
        if tipo == "FOTO_TEXTO":
            return self.fotos.exists() or bool(self.texto.strip())
        return self.marcado

    def __str__(self):
        return f"{self.servico.nome} (OS #{self.os_id})"


class OsServicoExtraFoto(models.Model):
    uso = models.ForeignKey(OsServicoExtraUso, on_delete=models.CASCADE, related_name="fotos")
    foto = models.ImageField("Foto", upload_to="servicos_extra_fotos/")
    criado_em = models.DateTimeField("Enviada em", auto_now_add=True)

    class Meta:
        verbose_name = "Foto de serviço extra"
        verbose_name_plural = "Fotos de serviço extra"
        ordering = ["criado_em"]

    def __str__(self):
        return f"Foto de {self.uso.servico.nome}"
