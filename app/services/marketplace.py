"""Regras de negócio do marketplace, sem dependência da camada HTTP."""

from datetime import date, timedelta
from decimal import Decimal

from app.core.exceptions import AcessoNaoAutorizado, RecursoNaoEncontrado, ValorInvalido
from app.models import Doacao, ItemPedido, Pedido, Produto, Usuario
from app.repositories import MarketplaceRepositorio

FRETE_FIXO = Decimal("21.90")
TRANSICOES_PEDIDO = {
    "pendente": {"enviado", "cancelado"},
    "enviado": {"entregue", "cancelado"},
}


class MarketplaceServico:
    """Orquestra catálogo, pedidos, favoritos e campanhas solidárias."""

    def __init__(self, repositorio: MarketplaceRepositorio) -> None:
        self._repositorio = repositorio

    def listar_produtos(
        self,
        *,
        busca: str | None = None,
        categoria: str | None = None,
        status: str | None = None,
        vendedor_id: int | None = None,
        limite: int = 100,
        deslocamento: int = 0,
    ) -> tuple[list[Produto], int]:
        return self._repositorio.listar_produtos(
            busca=busca,
            categoria=categoria,
            status=status,
            vendedor_id=vendedor_id,
            limite=limite,
            deslocamento=deslocamento,
        )

    def listar_produtos_do_vendedor(
        self,
        vendedor_id: int,
        *,
        busca: str | None = None,
        categoria: str | None = None,
        status: str | None = None,
        limite: int = 100,
        deslocamento: int = 0,
    ) -> tuple[list[Produto], int]:
        return self._repositorio.listar_produtos(
            busca=busca,
            categoria=categoria,
            status=status,
            vendedor_id=vendedor_id,
            loja_publica=False,
            limite=limite,
            deslocamento=deslocamento,
        )

    def perfil_publico_da_loja(self, vendedor_id: int) -> dict[str, object]:
        vendedor = self._repositorio.loja_publica_por_id(vendedor_id)
        if vendedor is None:
            raise RecursoNaoEncontrado("Loja não encontrada.")
        return {
            "id": vendedor.id,
            "nome": vendedor.nome,
            "sobre": vendedor.sobre,
            "categoria_loja": vendedor.categoria_loja,
            "instagram": vendedor.instagram,
            "cidade": vendedor.cidade,
            "estado": vendedor.estado,
        }

    def criar_produto(self, vendedor: Usuario, dados: dict[str, object]) -> Produto:
        produto = Produto(vendedor_id=vendedor.id, **dados)
        return self._repositorio.salvar_produto(produto)

    def atualizar_produto(
        self, produto_id: int, vendedor_id: int, alteracoes: dict[str, object]
    ) -> Produto:
        produto = self._produto_do_vendedor(produto_id, vendedor_id)
        for campo, valor in alteracoes.items():
            setattr(produto, campo, valor)
        return self._repositorio.salvar_produto(produto)

    def remover_produto(self, produto_id: int, vendedor_id: int) -> None:
        produto = self._produto_do_vendedor(produto_id, vendedor_id)
        self._repositorio.remover_produto(produto)

    def listar_favoritos(self, usuario_id: int) -> list[int]:
        return self._repositorio.favoritos_do_usuario(usuario_id)

    def salvar_favorito(self, usuario_id: int, produto_id: int) -> None:
        self._produto_existente(produto_id)
        if not self._repositorio.favorito_existe(usuario_id, produto_id):
            self._repositorio.salvar_favorito(usuario_id, produto_id)

    def remover_favorito(self, usuario_id: int, produto_id: int) -> None:
        self._repositorio.remover_favorito(usuario_id, produto_id)

    def criar_pedido(
        self,
        comprador: Usuario,
        itens: list[dict[str, object]],
        endereco: str,
        cidade: str,
        pagamento: str,
    ) -> dict[str, object]:
        ids = [int(item["produto_id"]) for item in itens]
        if len(ids) != len(set(ids)):
            raise ValorInvalido("Cada peça única pode aparecer apenas uma vez no pedido.")
        produtos = [self._produto_existente(produto_id) for produto_id in ids]
        pedido = Pedido(
            comprador_id=comprador.id,
            endereco=endereco,
            cidade=cidade,
            forma_pagamento=pagamento,
            frete=FRETE_FIXO,
        )
        for item, produto in zip(itens, produtos, strict=True):
            if produto.status != "ativo" or not produto.vendedor.loja_visivel:
                raise ValorInvalido(f"A peça '{produto.nome}' não está disponível.")
            if item["tamanho"] != produto.tamanho:
                raise ValorInvalido(f"O tamanho da peça '{produto.nome}' mudou.")
            pedido.itens.append(
                ItemPedido(
                    produto_id=produto.id,
                    vendedor_id=produto.vendedor_id,
                    nome=produto.nome,
                    loja=produto.vendedor.nome,
                    tamanho=produto.tamanho,
                    preco_unitario=produto.preco,
                    quantidade=1,
                    status="pendente",
                )
            )
            produto.status = "reservado"
        self._repositorio.salvar_pedido(pedido)
        return self._pedido_do_comprador(pedido)

    def pedidos_do_comprador(self, comprador_id: int) -> list[dict[str, object]]:
        return [
            self._pedido_do_comprador(pedido)
            for pedido in self._repositorio.pedidos_do_comprador(comprador_id)
        ]

    def pedidos_do_vendedor(self, vendedor_id: int) -> list[dict[str, object]]:
        pedidos: list[dict[str, object]] = []
        for pedido in self._repositorio.pedidos_do_vendedor(vendedor_id):
            itens = [item for item in pedido.itens if item.vendedor_id == vendedor_id]
            pedidos.append(
                {
                    "id": str(pedido.id),
                    "cliente": pedido.comprador.nome,
                    "item": ", ".join(f"{item.nome} {item.tamanho}" for item in itens),
                    "data": pedido.criado_em.date(),
                    "total": sum(
                        (item.preco_unitario * item.quantidade for item in itens),
                        Decimal("0.00"),
                    ),
                    "status": self._status_dos_itens(itens),
                    "endereco": f"{pedido.endereco}, {pedido.cidade}",
                }
            )
        return pedidos

    def resumo_da_loja(self, vendedor_id: int) -> dict[str, object]:
        produtos, _ = self._repositorio.listar_produtos(
            vendedor_id=vendedor_id, limite=1000
        )
        pedidos = self._repositorio.pedidos_do_vendedor(vendedor_id)
        linhas = [
            item
            for pedido in pedidos
            for item in pedido.itens
            if item.vendedor_id == vendedor_id
        ]
        limite_mes = date.today() - timedelta(days=30)
        doacoes = self._repositorio.doacoes_do_usuario(vendedor_id)
        return {
            "ativos": sum(produto.status == "ativo" for produto in produtos),
            "pendentes": sum(item.status == "pendente" for item in linhas),
            "enviados": sum(item.status == "enviado" for item in linhas),
            "entregues": sum(item.status == "entregue" for item in linhas),
            "vendas_mes": sum(
                (
                    item.preco_unitario * item.quantidade
                    for pedido in pedidos
                    if pedido.criado_em.date() >= limite_mes
                    for item in pedido.itens
                    if item.vendedor_id == vendedor_id and item.status != "cancelado"
                ),
                Decimal("0.00"),
            ),
            "doacoes_concluidas": sum(doacao.status == "doada" for doacao in doacoes),
            "aguardando_coleta": sum(doacao.status == "coleta" for doacao in doacoes),
        }

    def participacoes_do_vendedor(self, vendedor_id: int) -> list[int]:
        return self._repositorio.participacoes_do_vendedor(vendedor_id)

    def atualizar_status_do_vendedor(
        self, pedido_id: int, vendedor_id: int, novo_status: str
    ) -> None:
        pedido = self._pedido_existente(pedido_id)
        itens = [item for item in pedido.itens if item.vendedor_id == vendedor_id]
        if not itens:
            raise AcessoNaoAutorizado("Este pedido não contém produtos da sua loja.")
        if any(novo_status not in TRANSICOES_PEDIDO.get(item.status, set()) for item in itens):
            raise ValorInvalido("A mudança de status não é permitida para este pedido.")
        for item in itens:
            item.status = novo_status
            if item.produto is not None:
                if novo_status == "cancelado" and item.produto.status == "reservado":
                    item.produto.status = "ativo"
                elif novo_status == "entregue":
                    item.produto.status = "esgotado"
        self._repositorio.salvar_alteracoes()

    def listar_campanhas(self) -> list[dict[str, object]]:
        campanhas = []
        for campanha in self._repositorio.campanhas():
            campanhas.append(
                {
                    "id": campanha.id,
                    "nome": campanha.nome,
                    "descricao": campanha.descricao,
                    "meta": campanha.meta,
                    "coletadas": campanha.coletadas_iniciais
                    + self._repositorio.quantidade_de_doacoes(campanha.id),
                    "status": campanha.status,
                    "inicio": campanha.inicio,
                }
            )
        return campanhas

    def alternar_participacao(
        self, vendedor_id: int, campanha_id: int
    ) -> bool:
        campanha = self._campanha_existente(campanha_id)
        if campanha.status != "ativa":
            raise ValorInvalido("Só é possível participar de campanhas ativas.")
        if self._repositorio.participacao_existe(vendedor_id, campanha_id):
            self._repositorio.remover_participacao(vendedor_id, campanha_id)
            return False
        self._repositorio.salvar_participacao(vendedor_id, campanha_id)
        return True

    def criar_doacao(
        self,
        usuario: Usuario,
        peca: str,
        nome_campanha: str,
        produto_id: int | None = None,
    ) -> dict[str, object]:
        campanha = self._repositorio.campanha_por_nome(nome_campanha)
        if campanha is None:
            raise RecursoNaoEncontrado("Campanha não encontrada.")
        if campanha.status != "ativa":
            raise ValorInvalido("Esta campanha ainda não está recebendo doações.")
        if usuario.papel == "seller":
            if not self._repositorio.participacao_existe(usuario.id, campanha.id):
                raise AcessoNaoAutorizado("Sua loja precisa participar da campanha antes de doar.")
            if produto_id is not None:
                produto = self._produto_do_vendedor(produto_id, usuario.id)
                if produto.status == "esgotado":
                    raise ValorInvalido("Não é possível doar uma peça esgotada.")
        elif produto_id is not None:
            raise ValorInvalido("Compradores devem descrever a peça sem informar produto de loja.")
        doacao = self._repositorio.salvar_doacao(
            Doacao(
                usuario_id=usuario.id,
                campanha_id=campanha.id,
                produto_id=produto_id,
                peca=peca,
                status="coleta",
                data=date.today(),
            )
        )
        return {
            "id": doacao.id,
            "peca": doacao.peca,
            "campanha": campanha.nome,
            "data": doacao.data,
            "status": doacao.status,
        }

    def doacoes_do_usuario(self, usuario_id: int) -> list[dict[str, object]]:
        return [
            {
                "id": doacao.id,
                "peca": doacao.peca,
                "campanha": doacao.campanha.nome,
                "data": doacao.data,
                "status": doacao.status,
            }
            for doacao in self._repositorio.doacoes_do_usuario(usuario_id)
        ]

    def _produto_do_vendedor(self, produto_id: int, vendedor_id: int) -> Produto:
        produto = self._produto_existente(produto_id)
        if produto.vendedor_id != vendedor_id:
            raise AcessoNaoAutorizado("Este produto pertence a outra loja.")
        return produto

    def _produto_existente(self, produto_id: int) -> Produto:
        produto = self._repositorio.produto_por_id(produto_id)
        if produto is None:
            raise RecursoNaoEncontrado("Produto não encontrado.")
        return produto

    def _pedido_existente(self, pedido_id: int) -> Pedido:
        pedido = self._repositorio.pedido_por_id(pedido_id)
        if pedido is None:
            raise RecursoNaoEncontrado("Pedido não encontrado.")
        return pedido

    def _campanha_existente(self, campanha_id: int):
        campanha = next(
            (item for item in self._repositorio.campanhas() if item.id == campanha_id),
            None,
        )
        if campanha is None:
            raise RecursoNaoEncontrado("Campanha não encontrada.")
        return campanha

    @staticmethod
    def _status_dos_itens(itens: list[ItemPedido]) -> str:
        estados = {item.status for item in itens}
        return next(iter(estados)) if len(estados) == 1 else "pendente"

    @staticmethod
    def _pedido_do_comprador(pedido: Pedido) -> dict[str, object]:
        return {
            "id": str(pedido.id),
            "data": pedido.criado_em.date(),
            "itens": [
                {
                    "nome": item.nome,
                    "loja": item.loja,
                    "tamanho": item.tamanho,
                    "preco": item.preco_unitario,
                    "quantidade": item.quantidade,
                }
                for item in pedido.itens
            ],
            "total": pedido.total,
            "status": pedido.status,
            "endereco": pedido.endereco,
            "cidade": pedido.cidade,
            "pagamento": pedido.forma_pagamento,
        }
