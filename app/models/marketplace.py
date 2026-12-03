"""Entidades do catálogo, pedidos e ações solidárias do marketplace."""

from __future__ import annotations

from decimal import Decimal

from sqlalchemy import (
    Column,
    Date,
    DateTime,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import relationship

from app.core.datas import agora_utc
from app.db.database import Base


class Produto(Base):
    """Peça anunciada por um vendedor."""

    __tablename__ = "produtos"

    id = Column(Integer, primary_key=True, index=True)
    vendedor_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    nome = Column(String(160), nullable=False)
    categoria = Column(String(80), nullable=False)
    publico = Column(String(30), nullable=False)
    tamanho = Column(String(20), nullable=False)
    cor = Column(String(60), nullable=False)
    preco = Column(Numeric(10, 2), nullable=False)
    status = Column(String(20), nullable=False, default="ativo")
    emoji = Column(String(16), nullable=False, default="👚")
    criado_em = Column(DateTime(timezone=True), nullable=False, default=agora_utc)

    vendedor = relationship("Usuario", back_populates="produtos")

    @property
    def loja(self) -> str:
        return self.vendedor.nome


class Favorito(Base):
    """Relação entre um comprador e uma peça salva."""

    __tablename__ = "favoritos"
    __table_args__ = (UniqueConstraint("usuario_id", "produto_id"),)

    id = Column(Integer, primary_key=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    produto_id = Column(Integer, ForeignKey("produtos.id", ondelete="CASCADE"), nullable=False, index=True)
    criado_em = Column(DateTime(timezone=True), nullable=False, default=agora_utc)

    produto = relationship("Produto")


class Pedido(Base):
    """Compra do comprador; itens guardam vendedor e status separadamente."""

    __tablename__ = "pedidos"

    id = Column(Integer, primary_key=True, index=True)
    comprador_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    endereco = Column(String(240), nullable=False)
    cidade = Column(String(120), nullable=False)
    forma_pagamento = Column(String(20), nullable=False)
    frete = Column(Numeric(10, 2), nullable=False)
    criado_em = Column(DateTime(timezone=True), nullable=False, default=agora_utc)

    comprador = relationship("Usuario")
    itens = relationship("ItemPedido", back_populates="pedido", cascade="all, delete-orphan")

    @property
    def total(self) -> Decimal:
        return sum(
            (item.preco_unitario * item.quantidade for item in self.itens),
            Decimal("0.00"),
        ) + self.frete

    @property
    def status(self) -> str:
        status_por_item = {item.status for item in self.itens}
        if status_por_item == {"cancelado"}:
            return "cancelado"
        if status_por_item == {"entregue"}:
            return "entregue"
        if status_por_item == {"enviado"}:
            return "enviado"
        return "pendente"


class ItemPedido(Base):
    """Snapshot imutável da peça comprada e andamento do vendedor responsável."""

    __tablename__ = "itens_pedido"

    id = Column(Integer, primary_key=True)
    pedido_id = Column(Integer, ForeignKey("pedidos.id", ondelete="CASCADE"), nullable=False, index=True)
    produto_id = Column(Integer, ForeignKey("produtos.id", ondelete="SET NULL"), nullable=True)
    vendedor_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    nome = Column(String(160), nullable=False)
    loja = Column(String(120), nullable=False)
    tamanho = Column(String(20), nullable=False)
    preco_unitario = Column(Numeric(10, 2), nullable=False)
    quantidade = Column(Integer, nullable=False, default=1)
    status = Column(String(20), nullable=False, default="pendente")

    pedido = relationship("Pedido", back_populates="itens")
    produto = relationship("Produto")
    vendedor = relationship("Usuario")


class Campanha(Base):
    """Campanha solidária apresentada nas telas de doação."""

    __tablename__ = "campanhas"

    id = Column(Integer, primary_key=True)
    nome = Column(String(120), nullable=False, unique=True)
    descricao = Column(Text, nullable=False)
    meta = Column(Integer, nullable=False)
    coletadas_iniciais = Column(Integer, nullable=False, default=0)
    status = Column(String(20), nullable=False, default="ativa")
    inicio = Column(String(20), nullable=True)


class ParticipacaoCampanha(Base):
    """Inscrição de um brechó em uma campanha."""

    __tablename__ = "participacoes_campanha"
    __table_args__ = (UniqueConstraint("vendedor_id", "campanha_id"),)

    id = Column(Integer, primary_key=True)
    vendedor_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    campanha_id = Column(Integer, ForeignKey("campanhas.id", ondelete="CASCADE"), nullable=False, index=True)
    criado_em = Column(DateTime(timezone=True), nullable=False, default=agora_utc)


class Doacao(Base):
    """Peça cadastrada por um comprador ou brechó para uma campanha."""

    __tablename__ = "doacoes"

    id = Column(Integer, primary_key=True, index=True)
    usuario_id = Column(Integer, ForeignKey("usuarios.id", ondelete="CASCADE"), nullable=False, index=True)
    campanha_id = Column(Integer, ForeignKey("campanhas.id"), nullable=False, index=True)
    produto_id = Column(Integer, ForeignKey("produtos.id", ondelete="SET NULL"), nullable=True)
    peca = Column(String(160), nullable=False)
    status = Column(String(20), nullable=False, default="coleta")
    data = Column(Date, nullable=False)

    usuario = relationship("Usuario")
    campanha = relationship("Campanha")
