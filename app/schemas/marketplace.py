"""Contratos da API do catálogo, pedidos e campanhas do Klozet."""

from datetime import date
from decimal import Decimal
from typing import Literal

from pydantic import AliasChoices, EmailStr, Field

from app.schemas.base import EsquemaDeEntrada, EsquemaDeSaida


class ProdutoCreate(EsquemaDeEntrada):
    nome: str = Field(min_length=2, max_length=160, validation_alias=AliasChoices("name", "nome"))
    categoria: str = Field(min_length=1, max_length=80, validation_alias=AliasChoices("category", "categoria"))
    publico: str = Field(min_length=1, max_length=30, validation_alias=AliasChoices("gender", "publico"))
    tamanho: str = Field(min_length=1, max_length=20, validation_alias=AliasChoices("size", "tamanho"))
    cor: str = Field(min_length=1, max_length=60, validation_alias=AliasChoices("color", "cor"))
    preco: Decimal = Field(gt=0, max_digits=10, decimal_places=2, validation_alias=AliasChoices("price", "preco"))
    status: Literal["ativo", "reservado", "esgotado"] = "ativo"
    emoji: str = Field(default="👚", max_length=16)


class ProdutoUpdate(EsquemaDeEntrada):
    nome: str | None = Field(default=None, min_length=2, max_length=160, validation_alias=AliasChoices("name", "nome"))
    categoria: str | None = Field(default=None, min_length=1, max_length=80, validation_alias=AliasChoices("category", "categoria"))
    publico: str | None = Field(default=None, min_length=1, max_length=30, validation_alias=AliasChoices("gender", "publico"))
    tamanho: str | None = Field(default=None, min_length=1, max_length=20, validation_alias=AliasChoices("size", "tamanho"))
    cor: str | None = Field(default=None, min_length=1, max_length=60, validation_alias=AliasChoices("color", "cor"))
    preco: Decimal | None = Field(default=None, gt=0, max_digits=10, decimal_places=2, validation_alias=AliasChoices("price", "preco"))
    status: Literal["ativo", "reservado", "esgotado"] | None = None
    emoji: str | None = Field(default=None, max_length=16)


class ProdutoOut(EsquemaDeSaida):
    id: int
    vendedor_id: int = Field(validation_alias=AliasChoices("vendedor_id", "sellerId"), serialization_alias="sellerId")
    nome: str = Field(validation_alias=AliasChoices("nome", "name"), serialization_alias="name")
    loja: str = Field(validation_alias=AliasChoices("loja", "shop"), serialization_alias="shop")
    categoria: str = Field(validation_alias=AliasChoices("categoria", "category"), serialization_alias="category")
    publico: str = Field(validation_alias=AliasChoices("publico", "gender"), serialization_alias="gender")
    tamanho: str = Field(validation_alias=AliasChoices("tamanho", "size"), serialization_alias="size")
    cor: str = Field(validation_alias=AliasChoices("cor", "color"), serialization_alias="color")
    preco: Decimal = Field(validation_alias=AliasChoices("preco", "price"), serialization_alias="price")
    status: str
    emoji: str


class ItemPedidoCreate(EsquemaDeEntrada):
    produto_id: int = Field(gt=0, validation_alias=AliasChoices("productId", "produtoId", "produto_id"))
    tamanho: str = Field(min_length=1, max_length=20, validation_alias=AliasChoices("size", "tamanho"))
    quantidade: int = Field(default=1, ge=1, le=1, validation_alias=AliasChoices("quantity", "quantidade"))


class PedidoCreate(EsquemaDeEntrada):
    itens: list[ItemPedidoCreate] = Field(
        min_length=1,
        max_length=50,
        validation_alias=AliasChoices("items", "itens"),
    )
    endereco: str = Field(min_length=5, max_length=240, validation_alias=AliasChoices("address", "endereco"))
    cidade: str = Field(min_length=2, max_length=120, validation_alias=AliasChoices("city", "cidade"))
    forma_pagamento: Literal["Pix", "Cartão", "Boleto"] = Field(
        validation_alias=AliasChoices("payment", "formaPagamento", "forma_pagamento")
    )


class ItemPedidoOut(EsquemaDeSaida):
    nome: str = Field(validation_alias=AliasChoices("nome", "name"), serialization_alias="name")
    loja: str = Field(validation_alias=AliasChoices("loja", "shop"), serialization_alias="shop")
    tamanho: str = Field(validation_alias=AliasChoices("tamanho", "size"), serialization_alias="size")
    preco: Decimal = Field(validation_alias=AliasChoices("preco", "price"), serialization_alias="price")
    quantidade: int = Field(validation_alias=AliasChoices("quantidade", "quantity"), serialization_alias="quantity")


class PedidoOut(EsquemaDeSaida):
    id: str
    data: date = Field(validation_alias=AliasChoices("data", "date"), serialization_alias="date")
    itens: list[ItemPedidoOut] = Field(validation_alias=AliasChoices("itens", "items"), serialization_alias="items")
    total: Decimal
    status: str
    endereco: str = Field(validation_alias=AliasChoices("endereco", "address"), serialization_alias="address")
    cidade: str = Field(validation_alias=AliasChoices("cidade", "city"), serialization_alias="city")
    pagamento: str = Field(validation_alias=AliasChoices("pagamento", "payment"), serialization_alias="payment")


class PedidoVendedorOut(EsquemaDeSaida):
    id: str
    cliente: str = Field(validation_alias=AliasChoices("cliente", "customer"), serialization_alias="customer")
    item: str
    data: date = Field(validation_alias=AliasChoices("data", "date"), serialization_alias="date")
    total: Decimal
    status: str
    endereco: str = Field(validation_alias=AliasChoices("endereco", "address"), serialization_alias="address")


class StatusPedidoIn(EsquemaDeEntrada):
    status: Literal["enviado", "entregue", "cancelado"]


class CampanhaOut(EsquemaDeSaida):
    id: int
    nome: str = Field(validation_alias=AliasChoices("nome", "name"), serialization_alias="name")
    descricao: str = Field(validation_alias=AliasChoices("descricao", "description"), serialization_alias="description")
    meta: int = Field(validation_alias=AliasChoices("meta", "goal"), serialization_alias="goal")
    coletadas: int = Field(validation_alias=AliasChoices("coletadas", "collected"), serialization_alias="collected")
    status: str
    inicio: str | None = Field(default=None, validation_alias=AliasChoices("inicio", "startsAt"), serialization_alias="startsAt")


class ParticipacaoOut(EsquemaDeSaida):
    participando: bool = Field(
        validation_alias=AliasChoices("participando", "participating"),
        serialization_alias="participating",
    )


class ResumoLojaOut(EsquemaDeSaida):
    ativos: int = Field(validation_alias=AliasChoices("ativos", "active"), serialization_alias="active")
    pendentes: int = Field(validation_alias=AliasChoices("pendentes", "pending"), serialization_alias="pending")
    enviados: int = Field(validation_alias=AliasChoices("enviados", "shipped"), serialization_alias="shipped")
    entregues: int = Field(validation_alias=AliasChoices("entregues", "delivered"), serialization_alias="delivered")
    vendas_mes: Decimal = Field(validation_alias=AliasChoices("vendas_mes", "monthSales"), serialization_alias="monthSales")
    doadas: int = Field(validation_alias=AliasChoices("doacoes_concluidas", "donatedDone"), serialization_alias="donatedDone")
    aguardando_coleta: int = Field(validation_alias=AliasChoices("aguardando_coleta", "awaiting"), serialization_alias="awaiting")


class LojaAtualizacao(EsquemaDeEntrada):
    nome: str | None = Field(default=None, min_length=2, max_length=120, validation_alias=AliasChoices("name", "nome"))
    sobre: str | None = Field(default=None, max_length=2000, validation_alias=AliasChoices("about", "sobre"))
    categoria_loja: str | None = Field(default=None, max_length=80, validation_alias=AliasChoices("category", "categoria"))
    instagram: str | None = Field(default=None, max_length=120)
    email_contato: EmailStr | None = Field(default=None, validation_alias=AliasChoices("email", "email_contato"))
    telefone: str | None = Field(default=None, max_length=30, validation_alias=AliasChoices("phone", "telefone"))
    cidade: str | None = Field(default=None, max_length=120, validation_alias=AliasChoices("city", "cidade"))
    estado: str | None = Field(default=None, min_length=2, max_length=2, validation_alias=AliasChoices("state", "estado"))
    notificar_pedidos: bool | None = Field(default=None, validation_alias=AliasChoices("notifyOrders", "notificar_pedidos"))
    loja_visivel: bool | None = Field(default=None, validation_alias=AliasChoices("visible", "loja_visivel"))
    participa_campanhas: bool | None = Field(default=None, validation_alias=AliasChoices("joinCampaigns", "participa_campanhas"))


class LojaOut(EsquemaDeSaida):
    nome: str = Field(validation_alias=AliasChoices("nome", "name"), serialization_alias="name")
    sobre: str | None = Field(default=None, validation_alias=AliasChoices("sobre", "about"), serialization_alias="about")
    categoria_loja: str | None = Field(default=None, validation_alias=AliasChoices("categoria_loja", "category"), serialization_alias="category")
    instagram: str | None = None
    email_contato: EmailStr | None = Field(validation_alias=AliasChoices("email_contato", "email"), serialization_alias="email")
    telefone: str | None = Field(default=None, validation_alias=AliasChoices("telefone", "phone"), serialization_alias="phone")
    cidade: str | None = Field(default=None, validation_alias=AliasChoices("cidade", "city"), serialization_alias="city")
    estado: str | None = Field(default=None, validation_alias=AliasChoices("estado", "state"), serialization_alias="state")
    notificar_pedidos: bool = Field(validation_alias=AliasChoices("notificar_pedidos", "notifyOrders"), serialization_alias="notifyOrders")
    loja_visivel: bool = Field(validation_alias=AliasChoices("loja_visivel", "visible"), serialization_alias="visible")
    participa_campanhas: bool = Field(validation_alias=AliasChoices("participa_campanhas", "joinCampaigns"), serialization_alias="joinCampaigns")


class LojaPublicaOut(EsquemaDeSaida):
    id: int
    nome: str = Field(validation_alias=AliasChoices("nome", "name"), serialization_alias="name")
    sobre: str | None = Field(default=None, validation_alias=AliasChoices("sobre", "about"), serialization_alias="about")
    categoria_loja: str | None = Field(default=None, validation_alias=AliasChoices("categoria_loja", "category"), serialization_alias="category")
    instagram: str | None = None
    cidade: str | None = Field(default=None, validation_alias=AliasChoices("cidade", "city"), serialization_alias="city")
    estado: str | None = Field(default=None, validation_alias=AliasChoices("estado", "state"), serialization_alias="state")


class DoacaoCreate(EsquemaDeEntrada):
    peca: str = Field(min_length=2, max_length=160, validation_alias=AliasChoices("piece", "peca"))
    campanha: str = Field(min_length=1, max_length=120, validation_alias=AliasChoices("campaign", "campanha"))
    produto_id: int | None = Field(default=None, gt=0, validation_alias=AliasChoices("productId", "produtoId", "produto_id"))


class DoacaoOut(EsquemaDeSaida):
    id: int
    peca: str = Field(validation_alias=AliasChoices("peca", "piece"), serialization_alias="piece")
    campanha: str = Field(validation_alias=AliasChoices("campanha", "campaign"), serialization_alias="campaign")
    data: date = Field(validation_alias=AliasChoices("data", "date"), serialization_alias="date")
    status: str
