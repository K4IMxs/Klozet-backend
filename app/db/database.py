"""Infraestrutura de banco: engine, fábrica de sessões e a classe Base do ORM."""

from __future__ import annotations
from collections.abc import Generator
from typing import Any
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.orm import Session, declarative_base, sessionmaker
from sqlalchemy.pool import StaticPool
from app.core.config import obter_configuracao
from sqlalchemy import text

def _opcoes_do_engine(url: str) -> dict[str, Any]:
    """O SQLAlchemy precisa de opções diferentes para SQLite e PostgreSQL."""

    if url.startswith("sqlite"):
        return {
            "connect_args": {"check_same_thread": False},
            "poolclass": StaticPool,
        }
    return {"pool_pre_ping": True}

_url = obter_configuracao().url_banco
engine = create_engine(_url, echo=False, **_opcoes_do_engine(_url))
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

def criar_tabelas() -> None:
    """Cria tabelas inexistentes e ajusta colunas antigas na tabela campanhas."""
    Base.metadata.create_all(bind=engine)

    with engine.begin() as conn:
        if conn.dialect.name == "postgresql":
            conn.execute(
                text(
                    "ALTER TABLE campanhas "
                    "ADD COLUMN IF NOT EXISTS coletadas_iniciais INTEGER NOT NULL DEFAULT 0;"
                )
            )
            conn.execute(
                text(
                    """
                    DO $$
                    BEGIN
                        IF EXISTS (
                            SELECT 1
                            FROM information_schema.columns
                            WHERE table_name = 'campanhas'
                              AND column_name = 'inicio_em'
                        )
                        AND NOT EXISTS (
                            SELECT 1
                            FROM information_schema.columns
                            WHERE table_name = 'campanhas'
                              AND column_name = 'inicio'
                        ) THEN
                            ALTER TABLE campanhas RENAME COLUMN inicio_em TO inicio;
                        END IF;
                    END
                    $$;
                    """
                )
           )

def _atualizar_colunas_de_usuario() -> None:
    """Atualiza instalações existentes sem remover nem recriar dados."""
    colunas = {
        "papel": "VARCHAR(20) NOT NULL DEFAULT 'buyer'",
        "telefone": "VARCHAR(30)",
        "cidade": "VARCHAR(120)",
        "estado": "VARCHAR(2)",
        "endereco": "VARCHAR(240)",
        "tamanho_preferido": "VARCHAR(20)",
        "foto": "TEXT",
        "sobre": "TEXT",
        "categoria_loja": "VARCHAR(80)",
        "instagram": "VARCHAR(120)",
        "email_contato": "VARCHAR(180)",
        "notificar_pedidos": "BOOLEAN NOT NULL DEFAULT TRUE",
        "loja_visivel": "BOOLEAN NOT NULL DEFAULT TRUE",
        "participa_campanhas": "BOOLEAN NOT NULL DEFAULT TRUE",
    }
    existentes = {coluna["name"] for coluna in inspect(engine).get_columns("usuarios")}
    with engine.begin() as conexao:
        for nome, definicao in colunas.items():
            if nome not in existentes:
                conexao.execute(text(f"ALTER TABLE usuarios ADD COLUMN {nome} {definicao}"))


def _popular_campanhas() -> None:
    """Cria campanhas de exemplo alinhadas às telas atuais do frontend."""
    from app.models import Campanha

    campanhas = (
        (1, "Inverno Solidário", "Agasalhos e peças de frio para famílias atendidas por ONGs parceiras em Minas Gerais.", 200, 90, "ativa", None),
        (2, "Volta às Aulas", "Uniformes e roupas infantis para crianças em início de ano letivo.", 150, 80, "ativa", None),
        (3, "Reconstrução do Sul", "Doações para famílias afetadas por enchentes no Rio Grande do Sul.", 300, 0, "embreve", "05/10"),
    )
    with SessionLocal() as sessao:
        existentes = {campanha.nome for campanha in sessao.query(Campanha).all()}
        for identificador, nome, descricao, meta, coletadas, status, inicio in campanhas:
            if nome not in existentes:
                sessao.add(
                    Campanha(
                        id=identificador,
                        nome=nome,
                        descricao=descricao,
                        meta=meta,
                        coletadas_iniciais=coletadas,
                        status=status,
                        inicio=inicio,
                    )
                )
        sessao.commit()

def obter_sessao() -> Generator[Session, None, None]:
    """Fornece uma sessão de banco de dados para uso em um contexto `with` ou como dependência do FastAPI."""

    sessao = SessionLocal()
    try:
        yield sessao
    finally:
        sessao.close()