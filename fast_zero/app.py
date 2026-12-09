import secrets
from hashlib import sha256
from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Query, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import asc, delete, desc, func, select
from sqlalchemy.orm import Session

from fast_zero.database import get_session
from fast_zero.models import (
    Campanha,
    Habilidade,
    Item,
    Personagem,
    Token,
    Usuario,
)
from fast_zero.schemas import (
    AtributosPayload,
    CampanhaList,
    CampanhaPublic,
    CampanhaSchema,
    HabilidadeCreate,
    HabilidadePublic,
    ImportacaoPersonagem,
    ItemCreate,
    ItemPublic,
    Message,
    PericiasPayload,
    PersonagemCreate,
    PersonagemList,
    PersonagemPublic,
    PersonagemUpdate,
    TokenRequest,
    TokenResponse,
    UsuarioCreate,
    UsuarioPublic,
    UsuarioUpdate,
)

app = FastAPI(
    title="Grimório — API REST de Fichas de RPG",
    description="API REST pura para comunicação máquina a máquina.",
    version="0.2.0",
    docs_url=None,
    redoc_url=None,
)

bearer = HTTPBearer(auto_error=False)
SessionDep = Annotated[Session, Depends(get_session)]


def senha_hash(senha: str) -> str:
    return sha256(senha.encode("utf-8")).hexdigest()


def erro(status_code: int, detail: str) -> HTTPException:
    return HTTPException(status_code=status_code, detail=detail)


def get_usuario_atual(
    session: SessionDep,
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
) -> Usuario:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise erro(status.HTTP_401_UNAUTHORIZED, "Token ausente ou inválido")
    token_db = session.scalar(
        select(Token).where(Token.token == credentials.credentials)
    )
    if token_db is None:
        raise erro(status.HTTP_401_UNAUTHORIZED, "Token ausente ou inválido")
    usuario = session.scalar(
        select(Usuario).where(Usuario.id == token_db.usuario_id)
    )
    if usuario is None:
        raise erro(status.HTTP_401_UNAUTHORIZED, "Token ausente ou inválido")
    return usuario


UsuarioAtualDep = Annotated[Usuario, Depends(get_usuario_atual)]


def get_personagem(
    personagem_id: int, usuario: Usuario, session: Session
) -> Personagem:
    personagem = session.scalar(
        select(Personagem).where(Personagem.id == personagem_id)
    )
    if personagem is None or personagem.proprietario_id != usuario.id:
        raise erro(status.HTTP_404_NOT_FOUND, "Personagem não encontrado")
    return personagem


@app.get("/", status_code=status.HTTP_200_OK, response_model=Message)
def read_root() -> Message:
    return Message(message="Grimório — API de Campanhas")


@app.post(
    "/usuarios",
    status_code=status.HTTP_201_CREATED,
    response_model=UsuarioPublic,
)
def create_usuario(payload: UsuarioCreate, session: SessionDep) -> Usuario:
    existente = session.scalar(
        select(Usuario).where(
            func.lower(Usuario.email) == payload.email.lower()
        )
    )
    if existente is not None:
        raise erro(status.HTTP_409_CONFLICT, "E-mail já cadastrado")

    usuario = Usuario(
        email=str(payload.email),
        nome=payload.nome,
        senha_hash=senha_hash(payload.senha),
    )
    session.add(usuario)
    session.commit()
    session.refresh(usuario)
    return usuario


@app.post("/auth/token", response_model=TokenResponse)
def login(payload: TokenRequest, session: SessionDep) -> TokenResponse:
    usuario = session.scalar(
        select(Usuario).where(
            func.lower(Usuario.email) == payload.email.lower()
        )
    )
    if usuario is None or usuario.senha_hash != senha_hash(payload.senha):
        raise erro(status.HTTP_401_UNAUTHORIZED, "Credenciais inválidas")

    token_str = secrets.token_urlsafe(32)
    session.add(Token(token=token_str, usuario_id=usuario.id))
    session.commit()
    return TokenResponse(access_token=token_str)


@app.get("/usuarios/me", response_model=UsuarioPublic)
def read_me(usuario: UsuarioAtualDep) -> Usuario:
    return usuario


@app.patch("/usuarios/me", response_model=UsuarioPublic)
def update_me(
    payload: UsuarioUpdate,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> Usuario:
    dados = payload.model_dump(exclude_unset=True)
    if "email" in dados:
        email_em_uso = session.scalar(
            select(Usuario).where(
                Usuario.id != usuario.id,
                func.lower(Usuario.email) == str(dados["email"]).lower(),
            )
        )
        if email_em_uso is not None:
            raise erro(status.HTTP_409_CONFLICT, "E-mail já cadastrado")
        dados["email"] = str(dados["email"])
    if "senha" in dados:
        usuario.senha_hash = senha_hash(dados.pop("senha"))
    for campo, valor in dados.items():
        setattr(usuario, campo, valor)

    session.commit()
    session.refresh(usuario)
    return usuario


@app.delete("/usuarios/me", status_code=status.HTTP_204_NO_CONTENT)
def delete_me(session: SessionDep, usuario: UsuarioAtualDep) -> None:
    session.execute(delete(Token).where(Token.usuario_id == usuario.id))
    session.delete(usuario)
    session.commit()


@app.post(
    "/personagens",
    status_code=status.HTTP_201_CREATED,
    response_model=PersonagemPublic,
)
def create_personagem(
    payload: PersonagemCreate,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> Personagem:
    data = payload.model_dump(mode="json")
    personagem = Personagem(**data, proprietario_id=usuario.id)
    session.add(personagem)
    session.commit()
    session.refresh(personagem)
    return personagem


@app.get("/personagens", response_model=PersonagemList)
def list_personagens(
    session: SessionDep,
    usuario: UsuarioAtualDep,
    favorito: bool | None = None,
    sistema_rpg: str | None = None,
    busca: str | None = None,
    pagina: int = Query(1, ge=1),
    limite: int = Query(50, ge=1, le=100),
    ordenacao: str = Query("id", pattern="^-?(id|nome|nivel|experiencia)$"),
) -> PersonagemList:
    filtros = [Personagem.proprietario_id == usuario.id]
    if favorito is not None:
        filtros.append(Personagem.favorito == favorito)
    if sistema_rpg:
        filtros.append(
            func.lower(Personagem.sistema_rpg) == sistema_rpg.lower()
        )
    if busca:
        filtros.append(Personagem.nome.ilike(f"%{busca}%"))

    total = session.scalar(
        select(func.count()).select_from(Personagem).where(*filtros)
    )
    campo = ordenacao.removeprefix("-")
    coluna = getattr(Personagem, campo)
    ordem = desc(coluna) if ordenacao.startswith("-") else asc(coluna)

    personagens = session.scalars(
        select(Personagem)
        .where(*filtros)
        .order_by(ordem)
        .offset((pagina - 1) * limite)
        .limit(limite)
    ).all()
    return PersonagemList(personagens=list(personagens), total=total or 0)


@app.get("/personagens/importar", include_in_schema=False)
def importacao_placeholder() -> None:
    raise erro(
        status.HTTP_405_METHOD_NOT_ALLOWED, "Use POST para importar uma ficha"
    )


@app.get("/personagens/{personagem_id}", response_model=PersonagemPublic)
def read_personagem(
    personagem_id: int,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> Personagem:
    return get_personagem(personagem_id, usuario, session)


@app.patch("/personagens/{personagem_id}", response_model=PersonagemPublic)
def update_personagem(
    personagem_id: int,
    payload: PersonagemUpdate,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> Personagem:
    personagem = get_personagem(personagem_id, usuario, session)
    dados = payload.model_dump(exclude_unset=True, mode="json")
    for campo, valor in dados.items():
        setattr(personagem, campo, valor)
    session.commit()
    session.refresh(personagem)
    return personagem


@app.delete(
    "/personagens/{personagem_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_personagem(
    personagem_id: int,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> None:
    personagem = get_personagem(personagem_id, usuario, session)
    session.execute(
        delete(Habilidade).where(Habilidade.personagem_id == personagem_id)
    )
    session.execute(delete(Item).where(Item.personagem_id == personagem_id))
    session.delete(personagem)
    session.commit()


@app.post(
    "/personagens/{personagem_id}/duplicar",
    status_code=status.HTTP_201_CREATED,
    response_model=PersonagemPublic,
)
def duplicate_personagem(
    personagem_id: int,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> Personagem:
    original = get_personagem(personagem_id, usuario, session)
    copia = Personagem(
        proprietario_id=usuario.id,
        nome=f"{original.nome} (cópia)",
        sistema_rpg=original.sistema_rpg,
        apelido=original.apelido,
        idade=original.idade,
        genero=original.genero,
        raca=original.raca,
        especie=original.especie,
        classe=original.classe,
        profissao=original.profissao,
        arquetipo=original.arquetipo,
        nivel=original.nivel,
        experiencia=original.experiencia,
        alinhamento=original.alinhamento,
        origem=original.origem,
        historia=original.historia,
        personalidade=original.personalidade,
        objetivos=original.objetivos,
        anotacoes=original.anotacoes,
        image_url=original.image_url,
        campanha_id=original.campanha_id,
        favorito=original.favorito,
        atributos=dict(original.atributos),
        pericias=list(original.pericias),
    )
    session.add(copia)
    session.commit()
    session.refresh(copia)
    return copia


@app.get(
    "/personagens/{personagem_id}/exportar",
    response_model=ImportacaoPersonagem,
)
def export_personagem(
    personagem_id: int,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> ImportacaoPersonagem:
    personagem = get_personagem(personagem_id, usuario, session)
    payload = PersonagemCreate.model_validate(personagem, from_attributes=True)
    return ImportacaoPersonagem(personagem=payload)


@app.post(
    "/personagens/importar",
    status_code=status.HTTP_201_CREATED,
    response_model=PersonagemPublic,
)
def import_personagem(
    payload: ImportacaoPersonagem,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> Personagem:
    return create_personagem(payload.personagem, session, usuario)


@app.get(
    "/personagens/{personagem_id}/atributos", response_model=AtributosPayload
)
def read_atributos(
    personagem_id: int,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> AtributosPayload:
    personagem = get_personagem(personagem_id, usuario, session)
    return AtributosPayload(atributos=personagem.atributos)


@app.put(
    "/personagens/{personagem_id}/atributos", response_model=AtributosPayload
)
def replace_atributos(
    personagem_id: int,
    payload: AtributosPayload,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> AtributosPayload:
    personagem = get_personagem(personagem_id, usuario, session)
    personagem.atributos = payload.model_dump(mode="json")["atributos"]
    session.commit()
    return payload


@app.get(
    "/personagens/{personagem_id}/pericias", response_model=PericiasPayload
)
def read_pericias(
    personagem_id: int,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> PericiasPayload:
    personagem = get_personagem(personagem_id, usuario, session)
    return PericiasPayload(pericias=personagem.pericias)


@app.post(
    "/personagens/{personagem_id}/habilidades",
    status_code=status.HTTP_201_CREATED,
    response_model=HabilidadePublic,
)
def create_habilidade(
    personagem_id: int,
    payload: HabilidadeCreate,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> Habilidade:
    get_personagem(personagem_id, usuario, session)
    habilidade = Habilidade(
        **payload.model_dump(), personagem_id=personagem_id
    )
    session.add(habilidade)
    session.commit()
    session.refresh(habilidade)
    return habilidade


@app.patch("/habilidades/{habilidade_id}", response_model=HabilidadePublic)
def update_habilidade(
    habilidade_id: int,
    payload: HabilidadeCreate,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> Habilidade:
    habilidade = session.scalar(
        select(Habilidade).where(Habilidade.id == habilidade_id)
    )
    if habilidade is None:
        raise erro(status.HTTP_404_NOT_FOUND, "Habilidade não encontrada")
    get_personagem(habilidade.personagem_id, usuario, session)
    for campo, valor in payload.model_dump().items():
        setattr(habilidade, campo, valor)
    session.commit()
    session.refresh(habilidade)
    return habilidade


@app.delete(
    "/habilidades/{habilidade_id}", status_code=status.HTTP_204_NO_CONTENT
)
def delete_habilidade(
    habilidade_id: int,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> None:
    habilidade = session.scalar(
        select(Habilidade).where(Habilidade.id == habilidade_id)
    )
    if habilidade is None:
        raise erro(status.HTTP_404_NOT_FOUND, "Habilidade não encontrada")
    get_personagem(habilidade.personagem_id, usuario, session)
    session.delete(habilidade)
    session.commit()


@app.get(
    "/personagens/{personagem_id}/inventario", response_model=list[ItemPublic]
)
def read_inventario(
    personagem_id: int,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> list[Item]:
    get_personagem(personagem_id, usuario, session)
    return list(
        session.scalars(
            select(Item).where(Item.personagem_id == personagem_id)
        ).all()
    )


@app.post(
    "/personagens/{personagem_id}/inventario",
    status_code=status.HTTP_201_CREATED,
    response_model=ItemPublic,
)
def create_item(
    personagem_id: int,
    payload: ItemCreate,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> Item:
    get_personagem(personagem_id, usuario, session)
    item = Item(**payload.model_dump(), personagem_id=personagem_id)
    session.add(item)
    session.commit()
    session.refresh(item)
    return item


@app.patch("/itens/{item_id}", response_model=ItemPublic)
def update_item(
    item_id: int,
    payload: ItemCreate,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> Item:
    item = session.scalar(select(Item).where(Item.id == item_id))
    if item is None:
        raise erro(status.HTTP_404_NOT_FOUND, "Item não encontrado")
    get_personagem(item.personagem_id, usuario, session)
    for campo, valor in payload.model_dump().items():
        setattr(item, campo, valor)
    session.commit()
    session.refresh(item)
    return item


@app.delete("/itens/{item_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_item(
    item_id: int,
    session: SessionDep,
    usuario: UsuarioAtualDep,
) -> None:
    item = session.scalar(select(Item).where(Item.id == item_id))
    if item is None:
        raise erro(status.HTTP_404_NOT_FOUND, "Item não encontrado")
    get_personagem(item.personagem_id, usuario, session)
    session.delete(item)
    session.commit()


# Campanhas permanecem públicas para preservar a primeira versão e os testes existentes.
@app.post(
    "/campanhas/",
    status_code=status.HTTP_201_CREATED,
    response_model=CampanhaPublic,
)
def create_campanha(campanha: CampanhaSchema, session: SessionDep) -> Campanha:
    registro = Campanha(**campanha.model_dump())
    session.add(registro)
    session.commit()
    session.refresh(registro)
    return registro


@app.get("/campanhas/", response_model=CampanhaList)
def read_campanhas(session: SessionDep) -> CampanhaList:
    campanhas = session.scalars(select(Campanha)).all()
    return CampanhaList(campanhas=list(campanhas))


@app.get("/campanhas/{campanha_id}", response_model=CampanhaPublic)
def read_campanha(campanha_id: int, session: SessionDep) -> Campanha:
    campanha = session.scalar(
        select(Campanha).where(Campanha.id == campanha_id)
    )
    if campanha is None:
        raise erro(status.HTTP_404_NOT_FOUND, "Campanha not found")
    return campanha


@app.put("/campanhas/{campanha_id}", response_model=CampanhaPublic)
def update_campanha(
    campanha_id: int, campanha: CampanhaSchema, session: SessionDep
) -> Campanha:
    registro = session.scalar(
        select(Campanha).where(Campanha.id == campanha_id)
    )
    if registro is None:
        raise erro(status.HTTP_404_NOT_FOUND, "Campanha not found")
    for campo, valor in campanha.model_dump().items():
        setattr(registro, campo, valor)
    session.commit()
    session.refresh(registro)
    return registro


@app.patch("/campanhas/{campanha_id}", response_model=CampanhaPublic)
def patch_campanha(
    campanha_id: int, campanha: CampanhaSchema, session: SessionDep
) -> Campanha:
    return update_campanha(campanha_id, campanha, session)


@app.delete("/campanhas/{campanha_id}", response_model=Message)
def delete_campanha(campanha_id: int, session: SessionDep) -> Message:
    campanha = session.scalar(
        select(Campanha).where(Campanha.id == campanha_id)
    )
    if campanha is None:
        raise erro(status.HTTP_404_NOT_FOUND, "Campanha not found")
    session.delete(campanha)
    session.commit()
    return Message(message="Campanha deleted")
