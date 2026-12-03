"""Consultas e persistência das entidades do marketplace."""

from sqlalchemy import func, or_
from sqlalchemy.orm import joinedload, selectinload

from app.models.marketplace import (
    Campanha,
    Doacao,
    Favorito,
    ItemPedido,
    ParticipacaoCampanha,
    Pedido,
    Produto,
)
from app.models.usuario import Usuario
from app.repositories.base import RepositorioBase


class MarketplaceRepositorio(RepositorioBase[Produto]):
    """Acesso aos dados de catálogo, compras e campanhas."""

    @property
    def modelo(self) -> type[Produto]:
        return Produto

    def listar_produtos(
        self,
        *,
        busca: str | None = None,
        categoria: str | None = None,
        status: str | None = None,
        vendedor_id: int | None = None,
        loja_publica: bool = True,
        limite: int = 100,
        deslocamento: int = 0,
    ) -> tuple[list[Produto], int]:
        consulta = self._sessao.query(Produto).options(joinedload(Produto.vendedor))
        if vendedor_id is not None:
            consulta = consulta.filter(Produto.vendedor_id == vendedor_id)
            if loja_publica:
                consulta = consulta.join(Produto.vendedor).filter(
                    Usuario.papel == "seller",
                    Usuario.loja_visivel.is_(True),
                )
        else:
            consulta = consulta.join(Produto.vendedor).filter(
                Usuario.papel == "seller",
                Usuario.loja_visivel.is_(True),
            )
        if busca:
            termo = f"%{busca.lower()}%"
            consulta = consulta.filter(
                or_(
                    func.lower(Produto.nome).like(termo),
                    func.lower(Produto.categoria).like(termo),
                    func.lower(Produto.cor).like(termo),
                )
            )
        if categoria:
            consulta = consulta.filter(Produto.categoria == categoria)
        if status:
            consulta = consulta.filter(Produto.status == status)
        total = consulta.count()
        produtos = (
            consulta.order_by(Produto.criado_em.desc(), Produto.id.desc())
            .offset(deslocamento)
            .limit(limite)
            .all()
        )
        return produtos, total

    def loja_publica_por_id(self, vendedor_id: int) -> Usuario | None:
        return (
            self._sessao.query(Usuario)
            .filter(
                Usuario.id == vendedor_id,
                Usuario.papel == "seller",
                Usuario.loja_visivel.is_(True),
            )
            .first()
        )

    def produto_por_id(self, produto_id: int) -> Produto | None:
        return (
            self._sessao.query(Produto)
            .options(joinedload(Produto.vendedor))
            .filter(Produto.id == produto_id)
            .first()
        )

    def salvar_produto(self, produto: Produto) -> Produto:
        return self.salvar(produto)

    def remover_produto(self, produto: Produto) -> None:
        self.remover(produto)

    def favoritos_do_usuario(self, usuario_id: int) -> list[int]:
        return [
            favorito.produto_id
            for favorito in self._sessao.query(Favorito)
            .filter(Favorito.usuario_id == usuario_id)
            .order_by(Favorito.criado_em.desc())
            .all()
        ]

    def favorito_existe(self, usuario_id: int, produto_id: int) -> bool:
        return (
            self._sessao.query(Favorito.id)
            .filter(
                Favorito.usuario_id == usuario_id,
                Favorito.produto_id == produto_id,
            )
            .first()
            is not None
        )

    def salvar_favorito(self, usuario_id: int, produto_id: int) -> None:
        self._sessao.add(Favorito(usuario_id=usuario_id, produto_id=produto_id))
        self._sessao.commit()

    def remover_favorito(self, usuario_id: int, produto_id: int) -> None:
        self._sessao.query(Favorito).filter(
            Favorito.usuario_id == usuario_id,
            Favorito.produto_id == produto_id,
        ).delete(synchronize_session=False)
        self._sessao.commit()

    def salvar_pedido(self, pedido: Pedido) -> Pedido:
        self._sessao.add(pedido)
        self._sessao.commit()
        self._sessao.refresh(pedido)
        return pedido

    def pedido_por_id(self, pedido_id: int) -> Pedido | None:
        return (
            self._sessao.query(Pedido)
            .options(
                joinedload(Pedido.comprador),
                selectinload(Pedido.itens).joinedload(ItemPedido.produto),
                selectinload(Pedido.itens).joinedload(ItemPedido.vendedor),
            )
            .filter(Pedido.id == pedido_id)
            .first()
        )

    def pedidos_do_comprador(self, comprador_id: int) -> list[Pedido]:
        return (
            self._sessao.query(Pedido)
            .options(
                joinedload(Pedido.comprador),
                selectinload(Pedido.itens).joinedload(ItemPedido.produto),
                selectinload(Pedido.itens).joinedload(ItemPedido.vendedor),
            )
            .filter(Pedido.comprador_id == comprador_id)
            .order_by(Pedido.criado_em.desc())
            .all()
        )

    def pedidos_do_vendedor(self, vendedor_id: int) -> list[Pedido]:
        return (
            self._sessao.query(Pedido)
            .join(Pedido.itens)
            .options(
                joinedload(Pedido.comprador),
                selectinload(Pedido.itens).joinedload(ItemPedido.produto),
                selectinload(Pedido.itens).joinedload(ItemPedido.vendedor),
            )
            .filter(ItemPedido.vendedor_id == vendedor_id)
            .distinct()
            .order_by(Pedido.criado_em.desc())
            .all()
        )

    def salvar_alteracoes(self) -> None:
        self._sessao.commit()

    def campanhas(self) -> list[Campanha]:
        return self._sessao.query(Campanha).order_by(Campanha.id).all()

    def campanha_por_nome(self, nome: str) -> Campanha | None:
        return self._sessao.query(Campanha).filter(Campanha.nome == nome).first()

    def participacao_existe(self, vendedor_id: int, campanha_id: int) -> bool:
        return (
            self._sessao.query(ParticipacaoCampanha.id)
            .filter(
                ParticipacaoCampanha.vendedor_id == vendedor_id,
                ParticipacaoCampanha.campanha_id == campanha_id,
            )
            .first()
            is not None
        )

    def salvar_participacao(self, vendedor_id: int, campanha_id: int) -> None:
        self._sessao.add(
            ParticipacaoCampanha(vendedor_id=vendedor_id, campanha_id=campanha_id)
        )
        self._sessao.commit()

    def remover_participacao(self, vendedor_id: int, campanha_id: int) -> None:
        self._sessao.query(ParticipacaoCampanha).filter(
            ParticipacaoCampanha.vendedor_id == vendedor_id,
            ParticipacaoCampanha.campanha_id == campanha_id,
        ).delete(synchronize_session=False)
        self._sessao.commit()

    def participacoes_do_vendedor(self, vendedor_id: int) -> list[int]:
        return [
            participacao.campanha_id
            for participacao in self._sessao.query(ParticipacaoCampanha)
            .filter(ParticipacaoCampanha.vendedor_id == vendedor_id)
            .order_by(ParticipacaoCampanha.campanha_id)
            .all()
        ]

    def quantidade_de_doacoes(self, campanha_id: int) -> int:
        return (
            self._sessao.query(func.count(Doacao.id))
            .filter(Doacao.campanha_id == campanha_id)
            .scalar()
            or 0
        )

    def salvar_doacao(self, doacao: Doacao) -> Doacao:
        self._sessao.add(doacao)
        self._sessao.commit()
        self._sessao.refresh(doacao)
        return doacao

    def doacoes_do_usuario(self, usuario_id: int) -> list[Doacao]:
        return (
            self._sessao.query(Doacao)
            .options(joinedload(Doacao.campanha))
            .filter(Doacao.usuario_id == usuario_id)
            .order_by(Doacao.data.desc(), Doacao.id.desc())
            .all()
        )
