"""Modelos de domínio: as entidades do sistema, com seus dados e suas regras.

Cada entidade é responsável por manter o próprio estado válido: o `Usuario`
normaliza o próprio e-mail e só aceita a senha em forma de hash.
"""
from app.models.tarefa import Tarefa
from app.models.token_redefinicao import TokenRedefinicao
from app.models.usuario import Usuario
from app.models.marketplace import (
    Campanha,
    Doacao,
    Favorito,
    ItemPedido,
    ParticipacaoCampanha,
    Pedido,
    Produto,
)

__all__ = [
    "Campanha",
    "Doacao",
    "Favorito",
    "ItemPedido",
    "ParticipacaoCampanha",
    "Pedido",
    "Produto",
    "Tarefa",
    "TokenRedefinicao",
    "Usuario",
]