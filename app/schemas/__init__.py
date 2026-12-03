"""Schemas Pydantic: o contrato de entrada e saída da API.

Aqui mora a tradução entre dois mundos de nomenclatura. O Python escreve
`criado_em`; o JSON que o front-end consome espera `criadoEm`. A conversão
acontece **na borda**, que é o lugar dela: o domínio fala Python idiomático e
estes schemas fazem a tradução automaticamente, pelo `alias_generator`.
`populate_by_name=True` mantém a compatibilidade: a API aceita tanto o nome em
camelCase quanto o nome em Python na entrada.
"""
from app.schemas.analytics import AnalyticsOut, ConcluidasNoDia
from app.schemas.base import DataHoraUTC, EsquemaDeEntrada, EsquemaDeSaida
from app.schemas.marketplace import (
    CampanhaOut,
    DoacaoCreate,
    DoacaoOut,
    LojaAtualizacao,
    LojaOut,
    LojaPublicaOut,
    ParticipacaoOut,
    PedidoCreate,
    PedidoOut,
    PedidoVendedorOut,
    ProdutoCreate,
    ProdutoOut,
    ProdutoUpdate,
    ResumoLojaOut,
    StatusPedidoIn,
)
from app.schemas.tarefa import ResumoOut, TarefaCreate, TarefaOut, TarefaUpdate
from app.schemas.usuario import (
    EsqueciSenhaIn,
    MensagemOut,
    RedefinirSenhaIn,
    SessaoOut,
    UsuarioCreate,
    UsuarioLogin,
    UsuarioAtualizacao,
    UsuarioOut,
)

__all__ = [
    "AnalyticsOut",
    "CampanhaOut",
    "ConcluidasNoDia",
    "DataHoraUTC",
    "DoacaoCreate",
    "DoacaoOut",
    "EsquemaDeEntrada",
    "EsquemaDeSaida",
    "LojaAtualizacao",
    "LojaOut",
    "LojaPublicaOut",
    "ParticipacaoOut",
    "PedidoCreate",
    "PedidoOut",
    "PedidoVendedorOut",
    "ProdutoCreate",
    "ProdutoOut",
    "ProdutoUpdate",
    "ResumoLojaOut",
    "ResumoOut",
    "SessaoOut",
    "TarefaCreate",
    "TarefaOut",
    "TarefaUpdate",
    "StatusPedidoIn",
    "UsuarioCreate",
    "UsuarioAtualizacao",
    "UsuarioLogin",
    "UsuarioOut",
]