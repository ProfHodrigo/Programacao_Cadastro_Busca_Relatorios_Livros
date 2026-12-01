# Aula 7: exercícios guiados com arquivos PDF

**Data:** 01/12/2026

Continuamos na pasta do projeto da Aula 6, com o mesmo banco. Com o ambiente virtual ativo, executamos `python app.py` e abrimos `http://127.0.0.1:5000/livros`. Em **Livros**, filtramos por *horta*, abrimos os detalhes de um resultado e voltamos à lista. Assim conferimos a busca da Aula 6 antes de alterar o formulário. Depois de editar o código ou os templates de cada exercício, encerramos o servidor com `Ctrl+C`, executamos `python app.py` novamente e atualizamos a página. A pasta [projeto](projeto/) contém a versão concluída para conferência.

---

## 1. Escolher um arquivo no formulário

Vamos usar o [PDF de exemplo](materiais/leitura.pdf) ou um documento próprio. Em `templates/cadastrar.html`, trocamos a abertura do formulário por `<form method="post" enctype="multipart/form-data">`. Esse formato permite enviar os dados do livro e os bytes do arquivo no mesmo pedido. Antes do botão **Salvar**, incluímos o campo abaixo.

~~~html
<div class="mb-3">
    <label class="form-label" for="arquivo_pdf">Arquivo PDF (opcional)</label>
    <input id="arquivo_pdf" name="arquivo_pdf" type="file" accept=".pdf,application/pdf">
</div>
~~~

**Conferimos:** abrimos **Novo livro**, escolhemos o PDF e vemos o nome ao lado do seletor. Nesta etapa, apenas selecionamos o documento.

![Formulário de cadastro com leitura.pdf selecionado](imagens/01-escolha.png)

---

## 2. Receber o PDF no Flask

Em `app.py`, acrescentamos os imports abaixo. Logo depois de definir `CAMINHO_BANCO`, criamos a pasta dos arquivos e limitamos o tamanho da requisição inteira a 20 MiB.

~~~python
from uuid import uuid4
from flask import send_from_directory
from werkzeug.utils import secure_filename
~~~



~~~python
PASTA_UPLOADS = CAMINHO_BANCO.parent.parent / "uploads"
PASTA_UPLOADS.mkdir(exist_ok=True)
app.config["MAX_CONTENT_LENGTH"] = 20 * 1024 * 1024
~~~

Antes de `ler_campos_livro()`, incluímos a função abaixo. Os campos de texto chegam por `request.form`. O arquivo chega por `request.files`. Verificamos a extensão no servidor porque o seletor do navegador permite mudar o tipo de arquivo exibido.

~~~python
def receber_pdf():
    arquivo = request.files.get("arquivo_pdf")
    if not arquivo or not arquivo.filename:
        return None
    if Path(arquivo.filename).suffix.lower() != ".pdf":
        raise ValueError("Escolham um arquivo com extensão .pdf")
    return arquivo
~~~

No `try` que valida os campos em `cadastrar_livro()`, acrescentamos `arquivo = receber_pdf()` logo após `campos = ler_campos_livro(request.form)`. O `except ValueError` existente mostra a mensagem.

**Conferimos:** preenchemos título e autor. Criamos `teste.txt` no editor, escolhemos **Todos os arquivos** no seletor, selecionamos o `.txt` e clicamos em **Salvar**. Recebemos a mensagem de extensão e o cadastro não aparece na lista. Aqui verificamos apenas o nome do arquivo.

---

## 3. Associar o arquivo ao livro

Abaixo de `receber_pdf()`, acrescentamos a função que grava o arquivo. Guardamos os bytes em `uploads/` e apenas o nome na coluna `arquivo_pdf`, já existente desde a Aula 4. O ID identifica o livro, `uuid4()` distingue versões com o mesmo nome e `secure_filename()` prepara o nome recebido para uso no disco.

~~~python
def salvar_pdf(conexao, id, arquivo):
    nome = f"{id}_{uuid4().hex}_{secure_filename(arquivo.filename)}"
    caminho = PASTA_UPLOADS / nome
    try:
        arquivo.save(caminho)
        conexao.execute("UPDATE livros SET arquivo_pdf = ? WHERE id = ?", (nome, id))
    except Exception:
        caminho.unlink(missing_ok=True)
        raise
    return caminho
~~~

No POST de `cadastrar_livro()`, substituímos o bloco que vai de `conexao = conectar()` até `conexao.close()` pelo trecho abaixo. Com `lastrowid`, usamos o ID que o banco acabou de gerar. Se a gravação falhar, desfazemos a transação e removemos o arquivo novo.

~~~python
conexao = conectar()
novo = None
try:
    cursor = conexao.execute(
        """
        INSERT INTO livros
        (titulo, autor, ano, categoria, editora, descricao)
        VALUES (?, ?, ?, ?, ?, ?)
        """,
        campos,
    )
    if arquivo:
        novo = salvar_pdf(conexao, cursor.lastrowid, arquivo)
    conexao.commit()
except Exception:
    conexao.rollback()
    if novo:
        novo.unlink(missing_ok=True)
    raise
finally:
    conexao.close()
~~~

**Conferimos:** cadastramos *Caderno da horta* com o PDF. Localizamos o novo arquivo em `uploads/`. Cadastramos *Caderno sem anexo*, com o mesmo autor e os campos de ano e categoria vazios. Verificamos que a pasta continua com o mesmo número de arquivos.

---

## 4. Baixar o PDF pelos detalhes

Em `app.py`, antes da chamada final a `criar_tabela()`, acrescentamos a rota de download. Reaproveitamos a consulta por ID da Aula 5. Com `as_attachment=True`, o navegador recebe o arquivo como anexo.

~~~python
@app.route("/livros/<int:id>/pdf")
def baixar_pdf(id):
    livro = buscar_livro(id)
    if livro is None or not livro["arquivo_pdf"]:
        return "PDF não encontrado", 404
    return send_from_directory(PASTA_UPLOADS, livro["arquivo_pdf"], as_attachment=True)
~~~

Em `templates/detalhes.html`, antes do link **Voltar à lista**, acrescentamos a escolha entre o botão e a mensagem.

~~~html
{% if livro.arquivo_pdf %}
    <a class="btn btn-primary" href="{{ url_for('baixar_pdf', id=livro.id) }}">Baixar PDF</a>
{% else %}
    <p>Sem PDF</p>
{% endif %}
~~~

**Conferimos:** abrimos os detalhes de *Caderno da horta*, clicamos em **Baixar PDF** e abrimos o documento recebido. No cadastro sem anexo, vemos **Sem PDF**. Se acrescentarmos `/pdf` à URL desse livro, recebemos 404.

![Detalhes de Caderno da horta com o botão Baixar PDF](imagens/02-download.png)

---

## 5. Trocar o PDF e conservar o cadastro

Na validação do POST de `editar_livro()`, também acrescentamos `arquivo = receber_pdf()` logo após ler os campos. Na mesma rota, substituímos de `conexao = conectar()` até o teste de `resultado.rowcount`, inclusive. Mantemos o redirecionamento final aos detalhes.

~~~python
conexao = conectar()
novo = None
antigo = None
try:
    conexao.execute("BEGIN IMMEDIATE")
    atual = conexao.execute("SELECT arquivo_pdf FROM livros WHERE id = ?", (id,)).fetchone()
    if atual is None:
        return "Livro não encontrado", 404
    antigo = atual["arquivo_pdf"]
    conexao.execute(
        """
        UPDATE livros
        SET titulo = ?, autor = ?, ano = ?, categoria = ?,
            editora = ?, descricao = ?
        WHERE id = ?
        """,
        (*campos, id),
    )
    if arquivo:
        novo = salvar_pdf(conexao, id, arquivo)
    conexao.commit()
except Exception:
    conexao.rollback()
    if novo:
        novo.unlink(missing_ok=True)
    raise
finally:
    conexao.close()

if novo and antigo:
    (PASTA_UPLOADS / antigo).unlink(missing_ok=True)
~~~

Com `BEGIN IMMEDIATE`, reservamos a escrita enquanto consultamos o nome atual e atualizamos o registro. Só apagamos o arquivo anterior depois de confirmar a troca.

**Conferimos:** editamos o título sem escolher arquivo e baixamos o PDF novamente. Depois selecionamos o PDF de exemplo outra vez. O ID do livro permanece igual e em `uploads/` o arquivo anterior dá lugar ao novo.

---

## 6. Excluir um livro com anexo

Em `excluir_livro()`, substituímos de `conexao = conectar()` até o teste de `resultado.rowcount`, inclusive. Mantemos o teste de tamanho do ID e o redirecionamento. Precisamos ler o nome do arquivo antes de apagar a linha do banco.

~~~python
conexao = conectar()
try:
    conexao.execute("BEGIN IMMEDIATE")
    livro = conexao.execute("SELECT arquivo_pdf FROM livros WHERE id = ?", (id,)).fetchone()
    if livro is None:
        return "Livro não encontrado", 404
    conexao.execute("DELETE FROM livros WHERE id = ?", (id,))
    conexao.commit()
finally:
    conexao.close()
if livro["arquivo_pdf"]:
    (PASTA_UPLOADS / livro["arquivo_pdf"]).unlink(missing_ok=True)
~~~

**Conferimos:** nos detalhes do livro de teste com anexo, clicamos em **Excluir** e confirmamos. O livro sai da lista, seu arquivo desaparece de `uploads/` e os demais cadastros continuam disponíveis. Mantemos *Caderno sem anexo* e anotamos a contagem de **Livros** com os filtros limpos para começar a Aula 8.
