"""Endpoints do catálogo, das compras e das campanhas do Klozet."""

from typing import Annotated, Literal

from fastapi import APIRouter, Depends, Query, Response, status

from app.api.dependencies import (
    CompradorAtual,
    UsuarioAtual,
    VendedorAtual,
    obter_marketplace_servico,
    obter_usuario_servico,
)
from app.models import Usuario
from app.schemas import (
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
from app.services import MarketplaceServico, UsuarioServico

router = APIRouter(tags=["Marketplace"])
Servico = Annotated[MarketplaceServico, Depends(obter_marketplace_servico)]
ServicoUsuario = Annotated[UsuarioServico, Depends(obter_usuario_servico)]


def _perfil_da_loja(vendedor: Usuario) -> dict[str, object]:
    return {
        "nome": vendedor.nome,
        "sobre": vendedor.sobre,
        "categoria_loja": vendedor.categoria_loja,
        "instagram": vendedor.instagram,
        "email_contato": vendedor.email_contato or vendedor.email,
        "telefone": vendedor.telefone,
        "cidade": vendedor.cidade,
        "estado": vendedor.estado,
        "notificar_pedidos": vendedor.notificar_pedidos,
        "loja_visivel": vendedor.loja_visivel,
        "participa_campanhas": vendedor.participa_campanhas,
    }


@router.get(
    "/lojas/{vendedor_id}",
    response_model=LojaPublicaOut,
    summary="Consultar perfil público de uma loja",
)
def consultar_perfil_publico_da_loja(
    vendedor_id: int,
    servico: Servico,
) -> LojaPublicaOut:
    return servico.perfil_publico_da_loja(vendedor_id)


@router.get(
    "/loja/me",
    response_model=LojaOut,
    summary="Consultar perfil da loja",
)
def consultar_perfil_da_loja(vendedor: VendedorAtual) -> LojaOut:
    return _perfil_da_loja(vendedor)


@router.patch(
    "/loja/me",
    response_model=LojaOut,
    summary="Atualizar perfil da loja",
)
def atualizar_perfil_da_loja(
    dados: LojaAtualizacao,
    vendedor: VendedorAtual,
    servico_usuario: ServicoUsuario,
) -> LojaOut:
    atualizado = servico_usuario.atualizar_perfil(
        vendedor,
        dados.model_dump(exclude_unset=True),
    )
    return _perfil_da_loja(atualizado)


@router.get(
    "/produtos",
    response_model=list[ProdutoOut],
    summary="Listar produtos do marketplace",
)
def listar_produtos(
    servico: Servico,
    response: Response,
    busca: Annotated[str | None, Query(max_length=160, alias="q")] = None,
    categoria: Annotated[str | None, Query(max_length=80)] = None,
    vendedor_id: Annotated[int | None, Query(gt=0, alias="sellerId")] = None,
    status_produto: Annotated[
        Literal["ativo", "reservado", "esgotado"] | None, Query(alias="status")
    ] = None,
    limite: Annotated[int, Query(ge=1, le=100, alias="limit")] = 100,
    deslocamento: Annotated[int, Query(ge=0, alias="offset")] = 0,
) -> list[ProdutoOut]:
    """Lista peças de lojas visíveis, com busca e filtros opcionais."""
    produtos, total = servico.listar_produtos(
        busca=(busca or "").strip() or None,
        categoria=categoria,
        status=status_produto,
        vendedor_id=vendedor_id,
        limite=limite,
        deslocamento=deslocamento,
    )
    response.headers["X-Total-Count"] = str(total)
    return produtos


@router.get(
    "/produtos/meus",
    response_model=list[ProdutoOut],
    summary="Listar produtos da loja logada",
)
def listar_meus_produtos(
    vendedor: VendedorAtual,
    servico: Servico,
    response: Response,
    busca: Annotated[str | None, Query(max_length=160, alias="q")] = None,
    categoria: Annotated[str | None, Query(max_length=80)] = None,
    status_produto: Annotated[
        Literal["ativo", "reservado", "esgotado"] | None, Query(alias="status")
    ] = None,
    limite: Annotated[int, Query(ge=1, le=100, alias="limit")] = 100,
    deslocamento: Annotated[int, Query(ge=0, alias="offset")] = 0,
) -> list[ProdutoOut]:
    produtos, total = servico.listar_produtos_do_vendedor(
        vendedor.id,
        busca=(busca or "").strip() or None,
        categoria=categoria,
        status=status_produto,
        limite=limite,
        deslocamento=deslocamento,
    )
    response.headers["X-Total-Count"] = str(total)
    return produtos


@router.post(
    "/produtos",
    response_model=ProdutoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar produto",
)
def criar_produto(
    dados: ProdutoCreate,
    vendedor: VendedorAtual,
    servico: Servico,
) -> ProdutoOut:
    return servico.criar_produto(vendedor, dados.model_dump())


@router.patch(
    "/produtos/{produto_id}",
    response_model=ProdutoOut,
    summary="Atualizar produto da loja",
)
def atualizar_produto(
    produto_id: int,
    dados: ProdutoUpdate,
    vendedor: VendedorAtual,
    servico: Servico,
) -> ProdutoOut:
    return servico.atualizar_produto(
        produto_id,
        vendedor.id,
        dados.model_dump(exclude_unset=True, exclude_none=True),
    )


@router.delete(
    "/produtos/{produto_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remover produto da loja",
)
def remover_produto(
    produto_id: int,
    vendedor: VendedorAtual,
    servico: Servico,
) -> Response:
    servico.remover_produto(produto_id, vendedor.id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/favoritos",
    response_model=list[int],
    summary="Listar IDs de produtos salvos",
)
def listar_favoritos(comprador: CompradorAtual, servico: Servico) -> list[int]:
    return servico.listar_favoritos(comprador.id)


@router.put(
    "/favoritos/{produto_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Salvar produto nos favoritos",
)
def salvar_favorito(
    produto_id: int,
    comprador: CompradorAtual,
    servico: Servico,
) -> Response:
    servico.salvar_favorito(comprador.id, produto_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.delete(
    "/favoritos/{produto_id}",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Remover produto dos favoritos",
)
def remover_favorito(
    produto_id: int,
    comprador: CompradorAtual,
    servico: Servico,
) -> Response:
    servico.remover_favorito(comprador.id, produto_id)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.post(
    "/pedidos",
    response_model=PedidoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Finalizar compra",
)
def criar_pedido(
    dados: PedidoCreate,
    comprador: CompradorAtual,
    servico: Servico,
) -> PedidoOut:
    """Registra o método escolhido e cria pedido; não processa pagamento."""
    itens = [item.model_dump() for item in dados.itens]
    return servico.criar_pedido(
        comprador,
        itens,
        dados.endereco,
        dados.cidade,
        dados.forma_pagamento,
    )


@router.get(
    "/pedidos/meus",
    response_model=list[PedidoOut],
    summary="Consultar histórico de compras",
)
def listar_meus_pedidos(comprador: CompradorAtual, servico: Servico) -> list[PedidoOut]:
    return servico.pedidos_do_comprador(comprador.id)


@router.get(
    "/pedidos/vendedor",
    response_model=list[PedidoVendedorOut],
    summary="Listar pedidos recebidos pela loja",
)
def listar_pedidos_da_loja(
    vendedor: VendedorAtual, servico: Servico
) -> list[PedidoVendedorOut]:
    return servico.pedidos_do_vendedor(vendedor.id)


@router.get(
    "/loja/me/resumo",
    response_model=ResumoLojaOut,
    summary="Consultar indicadores da loja",
)
def resumo_da_loja(
    vendedor: VendedorAtual, servico: Servico
) -> ResumoLojaOut:
    return servico.resumo_da_loja(vendedor.id)


@router.patch(
    "/pedidos/{pedido_id}/status",
    status_code=status.HTTP_204_NO_CONTENT,
    summary="Atualizar andamento de um pedido da loja",
)
def atualizar_status_do_pedido(
    pedido_id: int,
    dados: StatusPedidoIn,
    vendedor: VendedorAtual,
    servico: Servico,
) -> Response:
    servico.atualizar_status_do_vendedor(pedido_id, vendedor.id, dados.status)
    return Response(status_code=status.HTTP_204_NO_CONTENT)


@router.get(
    "/campanhas",
    response_model=list[CampanhaOut],
    summary="Listar campanhas de doação",
)
def listar_campanhas(servico: Servico) -> list[CampanhaOut]:
    return servico.listar_campanhas()


@router.put(
    "/campanhas/{campanha_id}/participacao",
    response_model=ParticipacaoOut,
    summary="Alternar participação da loja em uma campanha",
)
def alternar_participacao(
    campanha_id: int,
    vendedor: VendedorAtual,
    servico: Servico,
) -> ParticipacaoOut:
    participando = servico.alternar_participacao(vendedor.id, campanha_id)
    return ParticipacaoOut(participando=participando)


@router.get(
    "/campanhas/minhas",
    response_model=list[int],
    summary="Listar campanhas da loja",
)
def listar_campanhas_da_loja(
    vendedor: VendedorAtual, servico: Servico
) -> list[int]:
    return servico.participacoes_do_vendedor(vendedor.id)


@router.get(
    "/doacoes",
    response_model=list[DoacaoOut],
    summary="Listar doações do usuário",
)
def listar_doacoes(usuario: UsuarioAtual, servico: Servico) -> list[DoacaoOut]:
    return servico.doacoes_do_usuario(usuario.id)


@router.post(
    "/doacoes",
    response_model=DoacaoOut,
    status_code=status.HTTP_201_CREATED,
    summary="Cadastrar uma peça para doação",
)
def criar_doacao(
    dados: DoacaoCreate,
    usuario: UsuarioAtual,
    servico: Servico,
) -> DoacaoOut:
    return servico.criar_doacao(
        usuario,
        dados.peca,
        dados.campanha,
        produto_id=dados.produto_id,
    )
