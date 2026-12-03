"""Provedores de dependência: montam os objetos que as rotas usam.

Concentrar a montagem aqui tem um efeito prático: a rota declara que precisa
de um `UsuarioServico` e não sabe quantas peças existem por trás dele. Se
amanhã o serviço passar a receber um colaborador novo, muda este módulo – e
nenhuma rota.
"""
from typing import Annotated
from fastapi import Depends
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session
from app.core.config import obter_configuracao
from app.core.email import EnviadorDeEmail, EnviadorNoConsole, EnviadorResend
from app.core.exceptions import AcessoNaoAutorizado, NaoAutentiado
from app.core.security import HashBcrypt, HashDeSenha, TokenJWT
from app.db.database import obter_sessao
from app.models import Usuario
from app.repositories import (
    MarketplaceRepositorio,
    TarefaRepositorio,
    TokenRedefinicaoRepositorio,
    UsuarioRepositorio,
)
from app.services import (
    AnalyticsServico,
    MarketplaceServico,
    SenhaServico,
    TarefaServico,
    UsuarioServico,
)
_esquema_bearer = HTTPBearer(auto_error=False, description="Token recebido no login.")
def obter_hasher() -> HashDeSenha:
    """Implementação de hash usada pela aplicação."""
    return HashBcrypt()
def obter_token() -> TokenJWT:
    """Emissor/leitor de tokens, com o segredo e a validade de configuração."""
    config = obter_configuracao()
    return TokenJWT(config.segredo_jwt(), config.jwt_expira_minutos)
def obter_usuario_servico(
    sessao: Session = Depends(obter_sessao),
    hasher: HashDeSenha = Depends(obter_hasher),
    tokens: TokenJWT = Depends(obter_token)
) -> UsuarioServico:
    """Serviço de usuários, com repositório e hasher já injetados."""
    return UsuarioServico(UsuarioRepositorio(sessao), hasher, tokens)

def obter_tarefa_servico(
    sessao: Session = Depends(obter_sessao)
) -> TarefaServico:
    """Serviço de tarefas, com repositório já injetado."""
    return TarefaServico(TarefaRepositorio(sessao))

def obter_analytics_servico(
        sessao: Session = Depends(obter_sessao)
) -> AnalyticsServico:
    """Serviço de análises, com repositório já injetado."""
    return AnalyticsServico(TarefaRepositorio(sessao))

def obter_enviador_de_email() -> EnviadorDeEmail:
    """Resend quando há chave no .env; sem chave, o e-mail aparece no terminal.

    Declarado como dependência: a rota recebe o enviador pronto, sem saber qual é.
    """
    config = obter_configuracao()
    if config.resend_api_key:
        return EnviadorResend(config.resend_api_key, config.email_remetente)
    return EnviadorNoConsole()

def obter_senha_servico(
    sessao: Session = Depends(obter_sessao),
    hasher: HashDeSenha = Depends(obter_hasher),
    enviador: EnviadorDeEmail = Depends(obter_enviador_de_email),
) -> SenhaServico:
    """Serviço do esqueci minha senha, com os dois repositórios na mesma sessão."""
    config = obter_configuracao()
    return SenhaServico(
        UsuarioRepositorio(sessao),
        TokenRedefinicaoRepositorio(sessao),
        hasher,
        enviador,
        config.frontend_url,
        config.redefinicao_expira_minutos,
    )

def obter_usuario_atual(
        credenciais: Annotated[
            HTTPAuthorizationCredentials | None, Depends(_esquema_bearer)
        ],
        servico: Annotated[UsuarioServico, Depends(obter_usuario_servico)]
) -> Usuario:
    """Identifica quem está fazendo a requisição, a partir do token."""
    if credenciais is None:
        raise NaoAutentiado()
    return servico.usuario_do_token(credenciais.credentials)
UsuarioAtual = Annotated[Usuario, Depends(obter_usuario_atual)]


def obter_vendedor_atual(usuario: UsuarioAtual) -> Usuario:
    """Exige uma conta de vendedor."""
    if usuario.papel != "seller":
        raise AcessoNaoAutorizado("Esta operação é exclusiva para vendedores.")
    return usuario


def obter_comprador_atual(usuario: UsuarioAtual) -> Usuario:
    """Exige uma conta de comprador."""
    if usuario.papel != "buyer":
        raise AcessoNaoAutorizado("Esta operação é exclusiva para compradores.")
    return usuario


def obter_marketplace_servico(
    sessao: Session = Depends(obter_sessao),
) -> MarketplaceServico:
    """Serviço do marketplace, com repositório e sessão já injetados."""
    return MarketplaceServico(MarketplaceRepositorio(sessao))


VendedorAtual = Annotated[Usuario, Depends(obter_vendedor_atual)]
CompradorAtual = Annotated[Usuario, Depends(obter_comprador_atual)]