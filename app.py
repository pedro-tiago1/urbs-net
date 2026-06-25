"""
URBS.NET — Plataforma de Denúncias Urbanas
==========================================

Back-end em Flask + SQLite que expõe uma API REST para registrar e
acompanhar problemas urbanos (buracos, iluminação, lixo, etc.) na cidade.

Endpoints principais:
    GET    /                       -> serve o frontend (templates/index.html)
    GET    /api/denuncias          -> lista todas as denúncias (filtros opcionais)
    POST   /api/denuncias          -> cria uma nova denúncia
    GET    /api/denuncias/<id>     -> retorna uma denúncia específica
    PUT    /api/denuncias/<id>     -> atualiza o status de uma denúncia
    DELETE /api/denuncias/<id>     -> remove uma denúncia
    GET    /api/stats              -> estatísticas agregadas (total, por status, por categoria)

Para rodar localmente:
    pip install -r requirements.txt
    python app.py
    # abra http://localhost:8080 no navegador
"""

import os
import sqlite3
from datetime import datetime

from flask import Flask, request, jsonify, render_template, g
from flask_cors import CORS

# ---------------------------------------------------------------------------
# Configuração básica
# ---------------------------------------------------------------------------
app = Flask(__name__)
CORS(app)  # libera o acesso à API a partir de outras origens (frontend separado, etc.)

# Caminho do banco. Pode ser sobrescrito por variável de ambiente — útil no deploy.
DATABASE = os.environ.get("URBS_DB", os.path.join(os.path.dirname(__file__), "urbs.db"))

# Valores aceitos. Centralizar aqui evita "magic strings" espalhadas pelo código.
CATEGORIAS = ["buraco", "iluminacao", "lixo", "calcada", "sinalizacao", "outro"]
STATUS_VALIDOS = ["pendente", "em_andamento", "resolvido"]


# ---------------------------------------------------------------------------
# Conexão com o banco
# ---------------------------------------------------------------------------
def get_db():
    """Reaproveita uma conexão por requisição (padrão recomendado no Flask)."""
    if "db" not in g:
        g.db = sqlite3.connect(DATABASE)
        g.db.row_factory = sqlite3.Row  # permite acessar colunas pelo nome
    return g.db


@app.teardown_appcontext
def close_db(exception=None):
    """Fecha a conexão automaticamente ao fim de cada requisição."""
    db = g.pop("db", None)
    if db is not None:
        db.close()


def init_db():
    """Cria a tabela de denúncias se ela ainda não existir."""
    db = sqlite3.connect(DATABASE)
    db.execute(
        """
        CREATE TABLE IF NOT EXISTS denuncias (
            id            INTEGER PRIMARY KEY AUTOINCREMENT,
            titulo        TEXT    NOT NULL,
            descricao     TEXT    NOT NULL,
            categoria     TEXT    NOT NULL,
            bairro        TEXT    NOT NULL,
            status        TEXT    NOT NULL DEFAULT 'pendente',
            data_criacao  TEXT    NOT NULL
        )
        """
    )
    db.commit()
    db.close()


# ---------------------------------------------------------------------------
# Funções auxiliares
# ---------------------------------------------------------------------------
def denuncia_para_dict(row):
    """Converte uma linha do SQLite em um dicionário (vira JSON limpo)."""
    return {
        "id": row["id"],
        "titulo": row["titulo"],
        "descricao": row["descricao"],
        "categoria": row["categoria"],
        "bairro": row["bairro"],
        "status": row["status"],
        "data_criacao": row["data_criacao"],
    }


# ---------------------------------------------------------------------------
# Rota do frontend
# ---------------------------------------------------------------------------
@app.route("/")
def index():
    return render_template("index.html")


# ---------------------------------------------------------------------------
# API REST — CRUD de denúncias
# ---------------------------------------------------------------------------
@app.route("/api/denuncias", methods=["GET"])
def listar_denuncias():
    """Lista denúncias. Aceita filtros opcionais ?status= e ?categoria=."""
    status = request.args.get("status")
    categoria = request.args.get("categoria")

    query = "SELECT * FROM denuncias"
    condicoes = []
    parametros = []

    if status:
        condicoes.append("status = ?")
        parametros.append(status)
    if categoria:
        condicoes.append("categoria = ?")
        parametros.append(categoria)

    if condicoes:
        query += " WHERE " + " AND ".join(condicoes)
    query += " ORDER BY data_criacao DESC"

    linhas = get_db().execute(query, parametros).fetchall()
    return jsonify([denuncia_para_dict(l) for l in linhas])


@app.route("/api/denuncias/<int:denuncia_id>", methods=["GET"])
def obter_denuncia(denuncia_id):
    """Retorna uma única denúncia pelo id."""
    linha = get_db().execute(
        "SELECT * FROM denuncias WHERE id = ?", (denuncia_id,)
    ).fetchone()

    if linha is None:
        return jsonify({"erro": "Denúncia não encontrada"}), 404
    return jsonify(denuncia_para_dict(linha))


@app.route("/api/denuncias", methods=["POST"])
def criar_denuncia():
    """Cria uma nova denúncia a partir de um JSON enviado pelo cliente."""
    dados = request.get_json(silent=True) or {}

    titulo = (dados.get("titulo") or "").strip()
    descricao = (dados.get("descricao") or "").strip()
    categoria = (dados.get("categoria") or "").strip()
    bairro = (dados.get("bairro") or "").strip()

    # Validação dos campos obrigatórios
    if not titulo or not descricao or not bairro:
        return jsonify({"erro": "Título, descrição e bairro são obrigatórios"}), 400
    if categoria not in CATEGORIAS:
        return jsonify({"erro": f"Categoria inválida. Use uma de: {CATEGORIAS}"}), 400

    db = get_db()
    cursor = db.execute(
        """
        INSERT INTO denuncias (titulo, descricao, categoria, bairro, status, data_criacao)
        VALUES (?, ?, ?, ?, 'pendente', ?)
        """,
        (titulo, descricao, categoria, bairro, datetime.now().isoformat(timespec="seconds")),
    )
    db.commit()

    nova = db.execute(
        "SELECT * FROM denuncias WHERE id = ?", (cursor.lastrowid,)
    ).fetchone()
    return jsonify(denuncia_para_dict(nova)), 201


@app.route("/api/denuncias/<int:denuncia_id>", methods=["PUT"])
def atualizar_denuncia(denuncia_id):
    """Atualiza o status de uma denúncia (ex.: pendente -> resolvido)."""
    dados = request.get_json(silent=True) or {}
    novo_status = (dados.get("status") or "").strip()

    if novo_status not in STATUS_VALIDOS:
        return jsonify({"erro": f"Status inválido. Use um de: {STATUS_VALIDOS}"}), 400

    db = get_db()
    existe = db.execute(
        "SELECT id FROM denuncias WHERE id = ?", (denuncia_id,)
    ).fetchone()
    if existe is None:
        return jsonify({"erro": "Denúncia não encontrada"}), 404

    db.execute(
        "UPDATE denuncias SET status = ? WHERE id = ?", (novo_status, denuncia_id)
    )
    db.commit()

    atualizada = db.execute(
        "SELECT * FROM denuncias WHERE id = ?", (denuncia_id,)
    ).fetchone()
    return jsonify(denuncia_para_dict(atualizada))


@app.route("/api/denuncias/<int:denuncia_id>", methods=["DELETE"])
def remover_denuncia(denuncia_id):
    """Remove uma denúncia pelo id."""
    db = get_db()
    existe = db.execute(
        "SELECT id FROM denuncias WHERE id = ?", (denuncia_id,)
    ).fetchone()
    if existe is None:
        return jsonify({"erro": "Denúncia não encontrada"}), 404

    db.execute("DELETE FROM denuncias WHERE id = ?", (denuncia_id,))
    db.commit()
    return jsonify({"mensagem": "Denúncia removida com sucesso"})


# ---------------------------------------------------------------------------
# API REST — Estatísticas
# ---------------------------------------------------------------------------
@app.route("/api/stats", methods=["GET"])
def estatisticas():
    """Retorna números agregados para alimentar gráficos/cards no frontend."""
    db = get_db()

    total = db.execute("SELECT COUNT(*) AS n FROM denuncias").fetchone()["n"]

    por_status = {
        row["status"]: row["n"]
        for row in db.execute(
            "SELECT status, COUNT(*) AS n FROM denuncias GROUP BY status"
        ).fetchall()
    }

    por_categoria = {
        row["categoria"]: row["n"]
        for row in db.execute(
            "SELECT categoria, COUNT(*) AS n FROM denuncias GROUP BY categoria"
        ).fetchall()
    }

    return jsonify(
        {
            "total": total,
            "por_status": por_status,
            "por_categoria": por_categoria,
        }
    )


# ---------------------------------------------------------------------------
# Ponto de entrada
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    init_db()  # garante que a tabela exista antes de subir o servidor
    # host="0.0.0.0" deixa o servidor acessível de fora (essencial no deploy AWS).
    # Porta 8080 para evitar o conflito com o AirPlay do macOS na 5000.
    app.run(host="0.0.0.0", port=8080, debug=True)
