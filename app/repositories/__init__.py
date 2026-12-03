"""Repositórios: a única camada que conversa com o banco de dados.

A regra é: serviço não sabe SQL, rota não sabe banco. Quem precisa de dados
pede a um repositório.
"""

from app.repositories.base import RepositorioBase
from app.repositories.marketplace import MarketplaceRepositorio
from app.repositories.tarefa import FiltroDeTarefas, PaginaDeTarefas, TarefaRepositorio
from app.repositories.token_redefinicao import TokenRedefinicaoRepositorio
from app.repositories.usuario import UsuarioRepositorio

__all__ = [
    "FiltroDeTarefas",
    "MarketplaceRepositorio",
    "PaginaDeTarefas",
    "RepositorioBase",
    "TarefaRepositorio",
    "TokenRedefinicaoRepositorio",
    "UsuarioRepositorio",
]