"""Contrato JSON de usuário."""

from typing import Literal
from pydantic import AliasChoices, EmailStr, Field, field_validator

from app.core.security import LIMITE_BYTES_SENHA
from app.schemas.base import DataHoraUTC, EsquemaDeEntrada, EsquemaDeSaida

class UsuarioCreate(EsquemaDeEntrada):
    """Dados recebidos no cadastro de usuário."""
    nome: str = Field(
        min_length=2,
        max_length=120,
        validation_alias=AliasChoices("name", "nome"),
    )
    email: EmailStr
    senha: str = Field(
        min_length=6,
        validation_alias=AliasChoices("password", "senha"),
    )
    telefone: str | None = Field(
        default=None,
        max_length=30,
        validation_alias=AliasChoices("phone", "telefone"),
    )
    papel: Literal["buyer", "seller"] = Field(
        default="buyer",
        validation_alias=AliasChoices("role", "papel"),
    )
    @field_validator("senha")
    @classmethod
    def _senha_cabe_no_bcrypt(cls, senha: str) -> str:
        """O bcrypt só aceita até 72 bytes – conferido em BYTES, não letras."""
        if len(senha.encode("utf-8")) > LIMITE_BYTES_SENHA:
            raise ValueError(f"A senha pode ter no máximo {LIMITE_BYTES_SENHA} bytes.")
        return senha
class UsuarioLogin(EsquemaDeEntrada):
    """Credenciais recebidas no login."""
    email: EmailStr
    senha: str = Field(validation_alias=AliasChoices("password", "senha"))
class UsuarioOut(EsquemaDeSaida):
    """Dados devolvidos sobre um usuário.
    Não declara a senha nem o hash – é o schema de saída que garante que eles
    nunca saiam da API, independentemente do que exista no modelo.
    """
    id: int
    nome: str = Field(
        validation_alias=AliasChoices("nome", "name"),
        serialization_alias="name",
    )
    email: EmailStr
    papel: Literal["buyer", "seller"] = Field(
        validation_alias=AliasChoices("papel", "role"),
        serialization_alias="role",
    )
    telefone: str | None = Field(
        default=None,
        validation_alias=AliasChoices("telefone", "phone"),
        serialization_alias="phone",
    )
    cidade: str | None = Field(default=None, validation_alias=AliasChoices("cidade", "city"), serialization_alias="city")
    estado: str | None = Field(default=None, validation_alias=AliasChoices("estado", "state"), serialization_alias="state")
    endereco: str | None = Field(default=None, validation_alias=AliasChoices("endereco", "address"), serialization_alias="address")
    tamanho_preferido: str | None = Field(default=None, validation_alias=AliasChoices("tamanho_preferido", "size"), serialization_alias="size")
    foto: str | None = Field(default=None, validation_alias=AliasChoices("foto", "photo"), serialization_alias="photo")
    sobre: str | None = Field(default=None, validation_alias=AliasChoices("sobre", "about"), serialization_alias="about")
    categoria_loja: str | None = Field(default=None, validation_alias=AliasChoices("categoria_loja", "category"), serialization_alias="category")
    instagram: str | None = None
    email_contato: EmailStr | None = Field(default=None, validation_alias=AliasChoices("email_contato", "contactEmail"), serialization_alias="contactEmail")
    notificar_pedidos: bool = Field(default=True, validation_alias=AliasChoices("notificar_pedidos", "notifyOrders"), serialization_alias="notifyOrders")
    loja_visivel: bool = Field(default=True, validation_alias=AliasChoices("loja_visivel", "visible"), serialization_alias="visible")
    participa_campanhas: bool = Field(default=True, validation_alias=AliasChoices("participa_campanhas", "joinCampaigns"), serialization_alias="joinCampaigns")
    criado_em: DataHoraUTC


class UsuarioAtualizacao(EsquemaDeEntrada):
    """Campos editáveis pelo próprio usuário; e-mail e papel não são alteráveis."""

    nome: str | None = Field(default=None, min_length=2, max_length=120, validation_alias=AliasChoices("name", "nome"))
    telefone: str | None = Field(default=None, max_length=30, validation_alias=AliasChoices("phone", "telefone"))
    cidade: str | None = Field(default=None, max_length=120, validation_alias=AliasChoices("city", "cidade"))
    estado: str | None = Field(default=None, min_length=2, max_length=2, validation_alias=AliasChoices("state", "estado"))
    endereco: str | None = Field(default=None, max_length=240, validation_alias=AliasChoices("address", "endereco"))
    tamanho_preferido: str | None = Field(default=None, max_length=20, validation_alias=AliasChoices("size", "tamanho_preferido"))
    foto: str | None = Field(default=None, max_length=1_000_000, validation_alias=AliasChoices("photo", "foto"))
    sobre: str | None = Field(default=None, max_length=2000, validation_alias=AliasChoices("about", "sobre"))
    categoria_loja: str | None = Field(default=None, max_length=80, validation_alias=AliasChoices("category", "categoria_loja"))
    instagram: str | None = Field(default=None, max_length=120)
    email_contato: EmailStr | None = Field(default=None, validation_alias=AliasChoices("contactEmail", "email_contato"))
    notificar_pedidos: bool | None = Field(default=None, validation_alias=AliasChoices("notifyOrders", "notificar_pedidos"))
    loja_visivel: bool | None = Field(default=None, validation_alias=AliasChoices("visible", "loja_visivel"))
    participa_campanhas: bool | None = Field(default=None, validation_alias=AliasChoices("joinCampaigns", "participa_campanhas"))
class SessaoOut(EsquemaDeSaida):
    """Resposta do login: o token de acesso e quem está logado.
    O cliente guarda `accessToken' e o envia em toda requisição protegida, no
    cabecalho `Authorization: Bearer <accessToken>`.
    """

    access_token: str
    token_type: str = "bearer"
    expira_em: DataHoraUTC
    usuario: UsuarioOut = Field(serialization_alias="user")

# ------------------------------------------------------ Recuperação de senha
class EsqueciSenhaIn(EsquemaDeEntrada):
    """Pedido do link de redefinição."""

    email: EmailStr

class RedefinirSenhaIn(EsquemaDeEntrada):
    """O token que veio no link e a senha nova."""
    token: str = Field(min_length=1)
    nova_senha: str = Field(min_length=6)

    @field_validator("nova_senha")
    @classmethod
    def _senha_cabe_no_bcrypt(cls, senha: str) -> str:
        """Mesma regra do cadastro: até 72 bytes."""
        if len(senha.encode("utf-8")) > LIMITE_BYTES_SENHA:
            raise ValueError(f"A senha pode ter no máximo {LIMITE_BYTES_SENHA} bytes.")
        return senha
    
class MensagemOut(EsquemaDeSaida):
    """Resposta que traz só uma frase, pronta para mostrar na tela."""
    mensagem: str
