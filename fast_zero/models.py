from datetime import datetime
from typing import Any

from sqlalchemy import JSON, ForeignKey, func
from sqlalchemy.orm import Mapped, mapped_column, registry

table_registry = registry()


@table_registry.mapped_as_dataclass
class Usuario:
    __tablename__ = "usuarios"

    id: Mapped[int] = mapped_column(init=False, primary_key=True)
    email: Mapped[str] = mapped_column(unique=True)
    senha_hash: Mapped[str]
    nome: Mapped[str | None] = mapped_column(default=None)
    criado_em: Mapped[datetime] = mapped_column(
        init=False, server_default=func.now()
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        init=False, server_default=func.now(), onupdate=func.now()
    )


@table_registry.mapped_as_dataclass
class Token:
    __tablename__ = "tokens"

    id: Mapped[int] = mapped_column(init=False, primary_key=True)
    token: Mapped[str] = mapped_column(unique=True)
    usuario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    criado_em: Mapped[datetime] = mapped_column(
        init=False, server_default=func.now()
    )


@table_registry.mapped_as_dataclass
class Campanha:
    __tablename__ = "campanhas"

    id: Mapped[int] = mapped_column(init=False, primary_key=True)
    nome: Mapped[str]
    sistema: Mapped[str]
    descricao: Mapped[str | None] = mapped_column(default=None)
    mestre: Mapped[str | None] = mapped_column(default=None)
    participantes: Mapped[list[int]] = mapped_column(
        JSON, default_factory=list
    )
    sessoes: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, default_factory=list
    )
    missoes: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, default_factory=list
    )
    notas: Mapped[list[str]] = mapped_column(JSON, default_factory=list)
    criado_em: Mapped[datetime] = mapped_column(
        init=False, server_default=func.now()
    )


@table_registry.mapped_as_dataclass
class Personagem:
    __tablename__ = "personagens"

    id: Mapped[int] = mapped_column(init=False, primary_key=True)
    proprietario_id: Mapped[int] = mapped_column(ForeignKey("usuarios.id"))
    nome: Mapped[str]
    sistema_rpg: Mapped[str]
    apelido: Mapped[str | None] = mapped_column(default=None)
    idade: Mapped[int | None] = mapped_column(default=None)
    genero: Mapped[str | None] = mapped_column(default=None)
    raca: Mapped[str | None] = mapped_column(default=None)
    especie: Mapped[str | None] = mapped_column(default=None)
    classe: Mapped[str | None] = mapped_column(default=None)
    profissao: Mapped[str | None] = mapped_column(default=None)
    arquetipo: Mapped[str | None] = mapped_column(default=None)
    nivel: Mapped[int] = mapped_column(default=1)
    experiencia: Mapped[int] = mapped_column(default=0)
    alinhamento: Mapped[str | None] = mapped_column(default=None)
    origem: Mapped[str | None] = mapped_column(default=None)
    historia: Mapped[str | None] = mapped_column(default=None)
    personalidade: Mapped[str | None] = mapped_column(default=None)
    objetivos: Mapped[str | None] = mapped_column(default=None)
    anotacoes: Mapped[str | None] = mapped_column(default=None)
    image_url: Mapped[str | None] = mapped_column(default=None)
    campanha_id: Mapped[int | None] = mapped_column(
        ForeignKey("campanhas.id"), default=None
    )
    favorito: Mapped[bool] = mapped_column(default=False)
    atributos: Mapped[dict[str, Any]] = mapped_column(
        JSON, default_factory=dict
    )
    pericias: Mapped[list[dict[str, Any]]] = mapped_column(
        JSON, default_factory=list
    )
    criado_em: Mapped[datetime] = mapped_column(
        init=False, server_default=func.now()
    )
    atualizado_em: Mapped[datetime] = mapped_column(
        init=False, server_default=func.now(), onupdate=func.now()
    )


@table_registry.mapped_as_dataclass
class Habilidade:
    __tablename__ = "habilidades"

    id: Mapped[int] = mapped_column(init=False, primary_key=True)
    personagem_id: Mapped[int] = mapped_column(ForeignKey("personagens.id"))
    nome: Mapped[str]
    descricao: Mapped[str | None] = mapped_column(default=None)
    categoria: Mapped[str | None] = mapped_column(default=None)
    nivel: Mapped[int | None] = mapped_column(default=None)
    custo: Mapped[str | None] = mapped_column(default=None)
    alcance: Mapped[str | None] = mapped_column(default=None)
    duracao: Mapped[str | None] = mapped_column(default=None)
    pre_requisitos: Mapped[list[str]] = mapped_column(
        JSON, default_factory=list
    )
    efeitos: Mapped[list[str]] = mapped_column(JSON, default_factory=list)
    usos_disponiveis: Mapped[int | None] = mapped_column(default=None)


@table_registry.mapped_as_dataclass
class Item:
    __tablename__ = "itens"

    id: Mapped[int] = mapped_column(init=False, primary_key=True)
    personagem_id: Mapped[int] = mapped_column(ForeignKey("personagens.id"))
    nome: Mapped[str]
    descricao: Mapped[str | None] = mapped_column(default=None)
    categoria: Mapped[str | None] = mapped_column(default=None)
    quantidade: Mapped[int] = mapped_column(default=1)
    peso: Mapped[float] = mapped_column(default=0.0)
    valor: Mapped[float] = mapped_column(default=0.0)
    equipado: Mapped[bool] = mapped_column(default=False)
    propriedades: Mapped[dict[str, Any]] = mapped_column(
        JSON, default_factory=dict
    )
