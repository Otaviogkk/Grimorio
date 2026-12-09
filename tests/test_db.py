from dataclasses import asdict

import pytest
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError

from fast_zero.models import (
    Campanha,
    Habilidade,
    Item,
    Personagem,
    Usuario,
)


def test_create_usuario(session):
    usuario = Usuario(
        email="mestre@rpg.com",
        senha_hash="hash123",
        nome="Mestre dos Magos",
    )
    session.add(usuario)
    session.commit()

    usuario_db = session.scalar(
        select(Usuario).where(Usuario.email == "mestre@rpg.com")
    )

    assert usuario_db is not None
    assert usuario_db.id == 1
    assert usuario_db.email == "mestre@rpg.com"
    assert usuario_db.nome == "Mestre dos Magos"
    assert usuario_db.criado_em is not None
    assert usuario_db.atualizado_em is not None


def test_usuario_email_unico(session):
    u1 = Usuario(email="unico@rpg.com", senha_hash="hash1")
    u2 = Usuario(email="unico@rpg.com", senha_hash="hash2")
    session.add(u1)
    session.commit()

    session.add(u2)
    with pytest.raises(IntegrityError):
        session.commit()


def test_create_campanha(session):
    campanha = Campanha(
        nome="A Mina Perdida de Phandelver",
        sistema="D&D 5e",
        descricao="Campanha introdutória",
        mestre="Mestre",
    )
    session.add(campanha)
    session.commit()

    campanha_db = session.scalar(
        select(Campanha).where(Campanha.nome == "A Mina Perdida de Phandelver")
    )

    assert campanha_db is not None
    assert campanha_db.id == 1
    assert campanha_db.sistema == "D&D 5e"
    assert campanha_db.participantes == []
    assert campanha_db.criado_em is not None


def test_create_personagem_habilidade_e_item(session):
    usuario = Usuario(email="jogador@rpg.com", senha_hash="hash")
    session.add(usuario)
    session.commit()

    campanha = Campanha(nome="Strahd", sistema="D&D 5e")
    session.add(campanha)
    session.commit()

    personagem = Personagem(
        proprietario_id=usuario.id,
        nome="Aragorn",
        sistema_rpg="D&D 5e",
        classe="Ranger",
        nivel=5,
        campanha_id=campanha.id,
        atributos={"forca": 16},
        pericias=[{"nome": "Atletismo", "valor": 5}],
    )
    session.add(personagem)
    session.commit()

    habilidade = Habilidade(
        personagem_id=personagem.id,
        nome="Ataque Extra",
        efeitos=["Realiza dois ataques por ação"],
    )
    item = Item(
        personagem_id=personagem.id,
        nome="Espada Longa",
        peso=1.5,
        valor=15.0,
        equipado=True,
    )
    session.add_all([habilidade, item])
    session.commit()

    personagem_db = session.scalar(
        select(Personagem).where(Personagem.nome == "Aragorn")
    )
    habilidade_db = session.scalar(
        select(Habilidade).where(Habilidade.personagem_id == personagem.id)
    )
    item_db = session.scalar(
        select(Item).where(Item.personagem_id == personagem.id)
    )

    assert personagem_db is not None
    assert asdict(personagem_db)["nome"] == "Aragorn"
    assert personagem_db.proprietario_id == usuario.id
    assert personagem_db.campanha_id == campanha.id
    assert habilidade_db is not None
    assert habilidade_db.nome == "Ataque Extra"
    assert item_db is not None
    assert item_db.equipado is True
