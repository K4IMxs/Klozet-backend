"""Operações de cadastro de usuários."""
from __future__ import annotations
from dataclasses import dataclass
from app.core.exceptions import (
    AcessoNaoAutorizado,
    CredenciaisInvalidas,
    EmailJaCadastrado,
    TokenInvalido,
    ValorInvalido,
)
from app.core.security import HashDeSenha, TokenEmitido, TokenJWT
from app.models import Usuario
from app.repositories import UsuarioRepositorio

@dataclass(frozen=True)
class Sessao:
    """Resultado de um login bem-sucedido: quem entrou e o token emitido"""
    usuario: Usuario
    token: TokenEmitido
class UsuarioServico:
    """Operações de cadastro de usuários."""
    def __init__(
            self, 
            repositorio: UsuarioRepositorio, 
            hasher: HashDeSenha,
            tokens: TokenJWT | None = None,
        ) -> None:
        self._repositorio = repositorio
        self._hasher = hasher
        self._tokens = tokens
    def cadastrar(
        self,
        nome: str,
        email: str,
        senha: str,
        papel: str = "buyer",
        telefone: str | None = None,
    ) -> Usuario:
        """Cadastra um usuário com a senha protegida por hash."""
        if self._repositorio.email_existe(email):
            raise EmailJaCadastrado()
        if papel not in {"buyer", "seller"}:
            raise ValorInvalido("O papel deve ser buyer ou seller.")
        usuario = Usuario(nome=nome, email=email, papel=papel, telefone=telefone)
        usuario.definir_senha(senha, self._hasher)  # RN-05
        return self._repositorio.salvar(usuario)

    def atualizar_perfil(
        self,
        usuario: Usuario,
        alteracoes: dict[str, str | bool | None],
    ) -> Usuario:
        """Atualiza somente os campos de perfil permitidos para o papel."""
        campos_comuns = {"nome", "telefone", "cidade", "estado", "foto"}
        campos_por_papel = {
            "buyer": campos_comuns | {"endereco", "tamanho_preferido"},
            "seller": campos_comuns
            | {
                "sobre",
                "categoria_loja",
                "instagram",
                "email_contato",
                "notificar_pedidos",
                "loja_visivel",
                "participa_campanhas",
            },
        }
        permitidos = campos_por_papel.get(usuario.papel, set())
        if any(campo not in permitidos for campo in alteracoes):
            raise AcessoNaoAutorizado("Você não pode alterar esses campos do perfil.")
        for campo, valor in alteracoes.items():
            setattr(usuario, campo, valor)
        return self._repositorio.salvar(usuario)
    def autenticar(self, email: str, senha: str) -> Usuario:
        """Confere e-mail e senha e devolve o usuário com token de acesso."""
        usuario = self._repositorio.buscar_por_email(email)
        if usuario is None or not usuario.senha_confere(senha, self._hasher):
            raise CredenciaisInvalidas()
        return usuario
    def entrar(self, email: str, senha: str) -> Sessao:
        """Autentica e emite o token de acesso."""
        usuario = self.autenticar(email, senha)
        return Sessao(usuario=usuario, token=self._exigir_tokens().emitir(usuario.id))

    def usuario_do_token(self, token: str) -> Usuario:
        """Devolve o dono de um token válido"""
        usuario_id = self._exigir_tokens().ler(token)
        usuario = self._repositorio.buscar_por_id(usuario_id)
        if usuario is None:
            raise TokenInvalido()
        return usuario
    def _exigir_tokens(self) -> TokenJWT:
        if self._tokens is None:
            raise RuntimeError("Usuario Servico foi montado sem emissor de tokens")
        return self._tokens