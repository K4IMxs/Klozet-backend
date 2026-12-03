"""Endpoints de usuário: cadastro.

A rota traduz HTTP em uma chamada de serviço e devolve o resultado. Não há
consulta ao banco, `if` de regra de negócio nem `raise HTTPException`: os erros
de negócio sobem com exceções de domínio e são convertido em código de status por `main.py`.
"""

from typing import Annotated
from fastapi import APIRouter, Depends, status
from app.api.dependencies import UsuarioAtual, obter_senha_servico, obter_usuario_servico
from app.schemas import (
    EsqueciSenhaIn,
    MensagemOut,
    RedefinirSenhaIn,
    SessaoOut,
    UsuarioCreate,
    UsuarioAtualizacao,
    UsuarioLogin,
    UsuarioOut,
)
from app.services import SenhaServico, UsuarioServico
router = APIRouter(prefix="/usuarios", tags=["Usuários"])
@router.post(
    "",
    response_model=UsuarioOut,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar usuário",
    responses={409: {"description": "E-mail ja cadastrado."}},
)
def cadastrar_usuario(
    dados: UsuarioCreate,
    servico: Annotated[UsuarioServico, Depends(obter_usuario_servico)],
) -> UsuarioOut:
    """Cadastra um novo usuário com a senha armazenada como hash."""
    return servico.cadastrar(
        dados.nome,
        dados.email,
        dados.senha,
        papel=dados.papel,
        telefone=dados.telefone,
    )

@router.post(
    "/login",
    response_model=SessaoOut,
    summary="Entrar (receber o token de acesso)",
    responses={401: {"description": "E-mail ou senha inválidos."}},
)
def entrar(
    dados: UsuarioLogin,
    servico: Annotated[UsuarioServico, Depends(obter_usuario_servico)],
) -> SessaoOut:
    """Autentica e devolve o token de acesso."""
    sessao = servico.entrar(dados.email, dados.senha)
    return SessaoOut(
        access_token=sessao.token.valor,
        expira_em=sessao.token.expira_em,
        usuario=UsuarioOut.model_validate(sessao.usuario)
)
@router.get(
    "/me",
    response_model=UsuarioOut,
    summary="Consultar o usuário logado",
    responses={401: {"description": "Sem token, ou token invalido/expirado."}},
)
def quem_sou_eu(usuario: UsuarioAtual) -> UsuarioOut:
    """Devolve os dados do usuário dono do token de acesso."""
    return usuario


@router.patch(
    "/me",
    response_model=UsuarioOut,
    summary="Atualizar o próprio perfil",
)
def atualizar_perfil(
    dados: UsuarioAtualizacao,
    usuario: UsuarioAtual,
    servico: Annotated[UsuarioServico, Depends(obter_usuario_servico)],
) -> UsuarioOut:
    """Atualiza os dados de perfil sem permitir a troca de e-mail ou papel."""
    alteracoes = dados.model_dump(exclude_unset=True)
    return servico.atualizar_perfil(usuario, alteracoes)

@router.post(
    "/esqueci-senha",
    response_model=MensagemOut,
    summary="Pedir o link para redefinir a senha",
    responses={503: {"description": "O serviço de e-mail não respondeu"}},
)
def esqueci_senha(
    dados: EsqueciSenhaIn,
    servico: Annotated[SenhaServico, Depends(obter_senha_servico)],
) -> MensagemOut:
    """Envia um link de redefinição, se o e-mail estiver cadastrado.

    A resposta é a MESMA exista ou não a conta: não revela quem tem cadastro.
    """
    servico.solicitar_redefinicao(dados.email)
    return MensagemOut(
        mensagem="Se o e-mail estiver cadastrado, você vai receber um link para criar uma nova senha."
    )


@router.post(
    "/redefinir-senha",
    response_model=MensagemOut,
    summary="Criar uma nova senha com o link do e-mail",
    responses={422: {"description": "Link inválido, vencido ou já usado"}},
)
def redefinir_senha(
    dados: RedefinirSenhaIn,
    servico: Annotated[SenhaServico, Depends(obter_senha_servico)],
) -> MensagemOut:
    """Troca a senha usando o token do link. Cada link funciona uma vez só."""
    servico.redefinir(dados.token, dados.nova_senha)
    return MensagemOut(mensagem="Senha alterada. Entre com a nova senha.")