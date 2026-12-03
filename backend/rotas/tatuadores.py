# ============================================================
# rotas/tatuadores.py — CRUD de Tatuadores
# Descrição: Endpoints para gerenciar os tatuadores do estúdio.
#            Cada tatuador pertence a uma senioridade (FK).
# ============================================================

from fastapi import APIRouter, HTTPException
from mysql.connector.errors import IntegrityError
from pydantic import BaseModel
from typing import Optional, List
from database import conectar

router = APIRouter()

# Modelo de dados — lista de ids de estilo marcados no formulário
class EstilosDoTatuador(BaseModel):
    idestilos: List[int]

# Modelo de dados — define os campos que o tatuador deve ter
class Tatuador(BaseModel):
    nometatuador: str                     # obrigatório
    cpf: str                              # obrigatório
    email: Optional[str] = None           # opcional
    telefone: Optional[str] = None        # opcional
    datacontratacao: Optional[str] = None  # opcional
    idsenioridade: int                    # obrigatório — aponta para a tabela senioridade


# GET /tatuadores — lista todos os tatuadores, já com senioridade e estilos
@router.get("")
def listar_tatuadores():
    conn = conectar()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT tatuador.*, senioridade.nome AS senioridade,
               GROUP_CONCAT(estilo.descricao SEPARATOR ', ') AS estilos
        FROM tatuador
        JOIN senioridade ON tatuador.idsenioridade = senioridade.idsenioridade
        LEFT JOIN tatuador_estilo ON tatuador.idtatuador = tatuador_estilo.idtatuador
        LEFT JOIN estilo ON tatuador_estilo.idestilo = estilo.idestilo
        GROUP BY tatuador.idtatuador
    """)
    tatuadores = cursor.fetchall()
    conn.close()
    return tatuadores


# GET /tatuadores/{id} — busca um tatuador pelo ID
@router.get("/{id}")
def buscar_tatuador(id: int):
    conn = conectar()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("SELECT * FROM tatuador WHERE idtatuador = %s", (id,))
    tatuador = cursor.fetchone()
    conn.close()
    if not tatuador:
        return {"erro": "Tatuador não encontrado"}
    return tatuador


# GET /tatuadores/{id}/estilos — lista os estilos que esse tatuador já domina
@router.get("/{id}/estilos")
def listar_estilos_do_tatuador(id: int):
    conn = conectar()
    cursor = conn.cursor(dictionary=True)
    cursor.execute("""
        SELECT estilo.idestilo, estilo.descricao
        FROM tatuador_estilo
        JOIN estilo ON tatuador_estilo.idestilo = estilo.idestilo
        WHERE tatuador_estilo.idtatuador = %s
    """, (id,))
    estilos = cursor.fetchall()
    conn.close()
    return estilos


# POST /tatuadores — cadastra um novo tatuador
@router.post("")
def criar_tatuador(tatuador: Tatuador):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        """INSERT INTO tatuador (nometatuador, cpf, email, telefone, datacontratacao, idsenioridade)
           VALUES (%s, %s, %s, %s, %s, %s)""",
        (tatuador.nometatuador, tatuador.cpf, tatuador.email,
         tatuador.telefone, tatuador.datacontratacao, tatuador.idsenioridade)
    )
    novo_id = cursor.lastrowid   # o ID gerado para o novo tatuador
    conn.commit()
    conn.close()
    return {"mensagem": "Tatuador cadastrado com sucesso", "idtatuador": novo_id}


# PUT /tatuadores/{id} — atualiza um tatuador existente
@router.put("/{id}")
def atualizar_tatuador(id: int, tatuador: Tatuador):
    conn = conectar()
    cursor = conn.cursor()
    cursor.execute(
        """UPDATE tatuador
           SET nometatuador=%s, cpf=%s, email=%s, telefone=%s, datacontratacao=%s, idsenioridade=%s
           WHERE idtatuador=%s""",
        (tatuador.nometatuador, tatuador.cpf, tatuador.email,
         tatuador.telefone, tatuador.datacontratacao, tatuador.idsenioridade, id)
    )
    conn.commit()
    conn.close()
    return {"mensagem": "Tatuador atualizado com sucesso"}


# PUT /tatuadores/{id}/estilos — substitui a lista de estilos desse tatuador
@router.put("/{id}/estilos")
def atualizar_estilos_do_tatuador(id: int, dados: EstilosDoTatuador):
    conn = conectar()
    cursor = conn.cursor()

    cursor.execute("DELETE FROM tatuador_estilo WHERE idtatuador = %s", (id,))

    for idestilo in dados.idestilos:
        cursor.execute(
            "INSERT INTO tatuador_estilo (idtatuador, idestilo, dataestilo) VALUES (%s, %s, CURDATE())",
            (id, idestilo)
        )

    conn.commit()
    conn.close()
    return {"mensagem": "Estilos atualizados com sucesso"}


# DELETE /tatuadores/{id} — deleta um tatuador
@router.delete("/{id}")
def deletar_tatuador(id: int):
    conn = conectar()
    cursor = conn.cursor()

    try:
        cursor.execute(
            "SELECT idtatuador FROM tatuador WHERE idtatuador = %s FOR UPDATE",
            (id,)
        )
        if not cursor.fetchone():
            raise HTTPException(status_code=404, detail="Tatuador não encontrado")

        cursor.execute(
            "SELECT idagendamento FROM agendamento WHERE idtatuador = %s LIMIT 1",
            (id,)
        )
        if cursor.fetchone():
            raise HTTPException(
                status_code=409,
                detail="Não é possível excluir este tatuador porque existem agendamentos vinculados. O histórico foi preservado."
            )

        cursor.execute("DELETE FROM tatuador_estilo WHERE idtatuador = %s", (id,))
        cursor.execute("DELETE FROM tatuador WHERE idtatuador = %s", (id,))
        conn.commit()
        return {"mensagem": "Tatuador deletado com sucesso"}
    except HTTPException:
        conn.rollback()
        raise
    except IntegrityError as erro:
        conn.rollback()
        raise HTTPException(
            status_code=409,
            detail="Não foi possível excluir este tatuador porque há registros vinculados."
        ) from erro
    finally:
        cursor.close()
        conn.close()