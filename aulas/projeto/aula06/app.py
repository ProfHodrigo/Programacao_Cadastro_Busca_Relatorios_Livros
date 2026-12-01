import sqlite3
from pathlib import Path

from flask import Flask, redirect, render_template, request, url_for

app = Flask(__name__)
CAMINHO_BANCO = Path(__file__).resolve().parent / "database" / "biblioteca.db"


def conectar():
    conexao = sqlite3.connect(CAMINHO_BANCO)
    conexao.row_factory = sqlite3.Row
    return conexao


def criar_tabela():
    CAMINHO_BANCO.parent.mkdir(parents=True, exist_ok=True)
    conexao = conectar()
    try:
        conexao.execute("""
            CREATE TABLE IF NOT EXISTS livros (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                titulo TEXT NOT NULL,
                autor TEXT NOT NULL,
                ano INTEGER,
                categoria TEXT,
                editora TEXT,
                descricao TEXT,
                arquivo_pdf TEXT
            )
        """)
        conexao.commit()
    finally:
        conexao.close()


@app.route("/")
def inicio():
    return render_template("index.html")


@app.route("/livros")
def listar_livros():
    busca = request.args.get("busca", "").strip()
    sql = "SELECT * FROM livros WHERE 1=1"
    parametros = []
    if busca:
        sql += " AND (titulo LIKE ? OR autor LIKE ?)"
        termo = f"%{busca}%"
        parametros.extend([termo, termo])
    autor = request.args.get("autor", "").strip()
    ano = request.args.get("ano", "").strip()
    categoria = request.args.get("categoria", "").strip()
    if autor:
        sql += " AND autor = ?"
        parametros.append(autor)
    if ano:
        sql += " AND ano = ?"
        parametros.append(ano)
    if categoria:
        sql += " AND categoria = ?"
        parametros.append(categoria)
    sql += " ORDER BY titulo"

    conexao = conectar()
    try:
        livros = conexao.execute(sql, parametros).fetchall()
        categorias = conexao.execute("""
            SELECT DISTINCT categoria FROM livros
            WHERE categoria IS NOT NULL AND categoria <> ''
            ORDER BY categoria
        """).fetchall()
    finally:
        conexao.close()
    return render_template("livros.html", livros=livros, categorias=categorias)


def ler_campos_livro(form):
    titulo = form.get("titulo", "").strip()
    autor = form.get("autor", "").strip()
    ano_texto = form.get("ano", "").strip()
    categoria = form.get("categoria", "").strip()
    editora = form.get("editora", "").strip()
    descricao = form.get("descricao", "").strip()

    if not titulo or not autor:
        raise ValueError("Título e autor são obrigatórios")

    try:
        ano = int(ano_texto) if ano_texto else None
    except ValueError:
        raise ValueError("O ano deve ser um número inteiro") from None
    if ano is not None and not -(2**63) <= ano < 2**63:
        raise ValueError("Ano fora do intervalo de inteiros do SQLite")

    return titulo, autor, ano, categoria, editora, descricao


@app.route("/livros/cadastrar", methods=["GET", "POST"])
def cadastrar_livro():
    if request.method == "POST":
        try:
            campos = ler_campos_livro(request.form)
        except ValueError as erro:
            return str(erro), 400

        conexao = conectar()
        try:
            conexao.execute(
                """
                INSERT INTO livros
                (titulo, autor, ano, categoria, editora, descricao)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                campos,
            )
            conexao.commit()
        finally:
            conexao.close()
        return redirect(url_for("listar_livros"))

    return render_template("cadastrar.html")


def buscar_livro(id):
    if id >= 2**63:
        return None

    conexao = conectar()
    try:
        return conexao.execute(
            "SELECT * FROM livros WHERE id = ?", (id,)
        ).fetchone()
    finally:
        conexao.close()


@app.route("/livros/<int:id>")
def detalhar_livro(id):
    livro = buscar_livro(id)
    if livro is None:
        return "Livro não encontrado", 404
    return render_template("detalhes.html", livro=livro)


@app.route("/livros/<int:id>/editar", methods=["GET", "POST"])
def editar_livro(id):
    livro = buscar_livro(id)
    if livro is None:
        return "Livro não encontrado", 404

    if request.method == "GET":
        return render_template("cadastrar.html", livro=livro)

    try:
        campos = ler_campos_livro(request.form)
    except ValueError as erro:
        return str(erro), 400

    conexao = conectar()
    try:
        resultado = conexao.execute(
            """
            UPDATE livros
            SET titulo = ?, autor = ?, ano = ?, categoria = ?,
                editora = ?, descricao = ?
            WHERE id = ?
            """,
            (*campos, id),
        )
        conexao.commit()
    finally:
        conexao.close()

    if resultado.rowcount == 0:
        return "Livro não encontrado", 404
    return redirect(url_for("detalhar_livro", id=id))


@app.route("/livros/<int:id>/excluir", methods=["POST"])
def excluir_livro(id):
    if id >= 2**63:
        return "Livro não encontrado", 404

    conexao = conectar()
    try:
        resultado = conexao.execute(
            "DELETE FROM livros WHERE id = ?", (id,)
        )
        conexao.commit()
    finally:
        conexao.close()

    if resultado.rowcount == 0:
        return "Livro não encontrado", 404
    return redirect(url_for("listar_livros"))


criar_tabela()

if __name__ == "__main__":
    app.run()
