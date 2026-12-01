# Aula 8: exercícios guiados de relatórios e integração

**Data:** 08/12/2026

Continuamos na pasta do projeto da Aula 7, com o mesmo banco. Com o ambiente virtual ativo, executamos `python app.py` e abrimos `http://127.0.0.1:5000/livros`. Depois de editar o código ou os templates de cada exercício, encerramos o servidor com `Ctrl+C`, executamos `python app.py` novamente e atualizamos a página. A pasta [projeto](projeto/) contém a versão concluída para conferência.

---

## 1. Conferir quatro indicadores

Na lista, limpamos os filtros. Anotamos a quantidade de livros, contamos uma vez cada autor e procuramos o menor e o maior ano preenchido. Comparamos o total com a anotação do fim da Aula 7. Se começamos com os dez exemplos da Aula 6 e mantivemos *Caderno sem anexo*, contamos onze livros, com anos entre 2020 e 2024. O livro sem ano entra no total. A captura abaixo mostra apenas os dez exemplos originais.

Em `app.py`, antes da chamada final a `criar_tabela()`, acrescentamos a rota abaixo. `COUNT(*)` conta linhas, `DISTINCT` elimina nomes repetidos e `MIN` e `MAX` ignoram anos vazios.

~~~python
@app.route("/relatorios")
def relatorios():
    conexao = conectar()
    try:
        resumo = conexao.execute("""
            SELECT COUNT(*) AS livros, COUNT(DISTINCT autor) AS autores,
                   MIN(ano) AS primeiro, MAX(ano) AS ultimo
            FROM livros
        """).fetchone()
    finally:
        conexao.close()
    return render_template("relatorios.html", resumo=resumo)
~~~

Criamos `templates/relatorios.html` com este quadro. Quando o acervo ainda não tem ano preenchido, mostramos **Sem ano**.

~~~html
{% extends "base.html" %}
{% block conteudo %}
<h1>Relatórios do acervo</h1>
<table class="table">
    <caption>Resumo do acervo</caption>
    <tr><th>Total de livros</th><td>{{ resumo.livros }}</td></tr>
    <tr><th>Autores diferentes</th><td>{{ resumo.autores }}</td></tr>
    <tr><th>Ano mais antigo</th><td>{{ resumo.primeiro if resumo.primeiro is not none else "Sem ano" }}</td></tr>
    <tr><th>Ano mais recente</th><td>{{ resumo.ultimo if resumo.ultimo is not none else "Sem ano" }}</td></tr>
</table>
{% endblock %}
~~~

**Conferimos:** abrimos `/relatorios` e comparamos cada número com a anotação.

![Quadro de resumo com dez livros, três autores e os anos de 2020 a 2024](imagens/01-resumo.png)

---

## 2. Contar os livros de cada autor

No `try` da nova rota, depois de obter `resumo`, incluímos a consulta abaixo. Com `GROUP BY autor`, juntamos as linhas com o mesmo nome. Agora `COUNT(*)` conta os livros dentro de cada grupo.

~~~python
por_autor = conexao.execute("""
    SELECT autor, COUNT(*) AS quantidade FROM livros
    GROUP BY autor ORDER BY quantidade DESC, autor
""").fetchall()
~~~

No retorno da rota, acrescentamos `por_autor=por_autor` depois de `resumo=resumo`. Em `relatorios.html`, antes de `{% endblock %}`, incluímos a tabela.

~~~html
<h2>Livros por autor</h2>
<table class="table">
    <thead><tr><th>Autor</th><th>Quantidade</th></tr></thead>
    <tbody>
        {% for item in por_autor %}
        <tr><td>{{ item.autor }}</td><td>{{ item.quantidade }}</td></tr>
        {% else %}
        <tr><td colspan="2">Sem dados para este grupo.</td></tr>
        {% endfor %}
    </tbody>
</table>
~~~

**Conferimos:** somamos a coluna **Quantidade** e comparamos com o total do quadro. Nos dez exemplos da Aula 6, quatro títulos são de Bia Melo. Localizamos sua linha e somamos eventuais cadastros adicionais da autora.

---

## 3. Agrupar por ano e categoria

Depois da consulta por autor, acrescentamos outras duas consultas. Para o ano, ordenamos do mais recente ao mais antigo. Para a categoria, mostramos primeiro os grupos com mais livros.

~~~python
por_ano = conexao.execute("""
    SELECT ano, COUNT(*) AS quantidade FROM livros WHERE ano IS NOT NULL
    GROUP BY ano ORDER BY ano DESC
""").fetchall()
por_categoria = conexao.execute("""
    SELECT categoria, COUNT(*) AS quantidade FROM livros
    WHERE categoria IS NOT NULL AND categoria <> ''
    GROUP BY categoria ORDER BY quantidade DESC, categoria
""").fetchall()
~~~

Substituímos o retorno da rota por:

~~~python
return render_template(
    "relatorios.html", resumo=resumo, por_autor=por_autor,
    por_ano=por_ano, por_categoria=por_categoria
)
~~~

No template, copiamos a tabela de autor duas vezes, ainda dentro do bloco. Fazemos as trocas abaixo em cada cópia.

| Trecho | Primeira cópia | Segunda cópia |
|---|---|---|
| Título | Livros por ano | Livros por categoria |
| Cabeçalho | Ano | Categoria |
| Lista do `for` | `por_ano` | `por_categoria` |
| Primeira célula | `{{ item.ano }}` | `{{ item.categoria }}` |

**Conferimos:** anotamos o total e, em outra aba, abrimos `/livros` e clicamos em **Novo livro**. Preenchemos título e autor, deixamos ano e categoria vazios e salvamos. Voltamos à aba do relatório e atualizamos a página. O total cresce em um, mas as duas tabelas mantêm suas quantidades. Excluímos esse cadastro de teste.

![Tabelas de livros por ano e por categoria com as quantidades agrupadas](imagens/02-grupos.png)

---

## 4. Percorrer o sistema pelo menu

Em `templates/base.html`, dentro de `nav`, substituímos o link **Biblioteca Virtual** pelos quatro links abaixo. Como as páginas herdam esse template, o menu aparece em todas elas.

~~~html
<a class="navbar-brand" href="{{ url_for('inicio') }}">Início</a>
<a class="navbar-brand" href="{{ url_for('listar_livros') }}">Livros</a>
<a class="navbar-brand" href="{{ url_for('cadastrar_livro') }}">Novo livro</a>
<a class="navbar-brand" href="{{ url_for('relatorios') }}">Relatórios</a>
~~~

**Conferimos:** saímos de **Início**, abrimos **Livros**, pesquisamos *horta* e entramos em **Detalhes**. Voltamos pelo menu e abrimos **Relatórios**. A busca mostra apenas os livros encontrados e o relatório continua contando o acervo inteiro.

---

## 5. Testar uma mudança de ponta a ponta

Usamos um livro de teste e anotamos o resultado obtido em cada linha. Guardamos o total inicial do relatório para a última comparação.

| Ação | Resultado esperado | Resultado obtido |
|---|---|---|
| Cadastrar com título só de espaços | Cadastro recusado | |
| Cadastrar com título, autor, ano, categoria e PDF | Livro na lista e download nos detalhes | |
| Baixar e abrir o PDF | Documento igual ao enviado | |
| Editar o autor e pesquisar pelo novo nome | Mesmo ID, nome atualizado | |
| Combinar ano e categoria | Livro entre os resultados | |
| Tentar trocar o PDF por um .txt | Edição recusada, PDF anterior disponível | |
| Excluir o livro e abrir o relatório | Total volta ao valor inicial | |

**Conferimos:** repetimos qualquer linha cujo resultado foi diferente e anotamos a ação e o que apareceu na tela.

---

## 6. Preparar a versão para a apresentação

Na pasta do projeto, escrevemos no `README.md` o nome da biblioteca, os integrantes, o objetivo, as funcionalidades e as tecnologias. Registramos também as instruções de instalação e execução e qualquer limitação observada nos testes. Para testar a execução, encerramos o servidor com `Ctrl+C` e abrimos o Prompt de Comando na pasta de `app.py`. Se for a primeira instalação nessa pasta, criamos o ambiente com `py -m venv .venv`. Em seguida executamos:

~~~bat
.venv\Scripts\activate.bat
py -m pip install -r requirements.txt
py app.py
~~~

**Conferimos:** abrimos o endereço exibido pelo Flask, navegamos até **Relatórios** e verificamos os dados. Comparamos o resultado com o [checklist do projeto final](../../projeto-final/checklist.md). No repositório da equipe, conferimos os arquivos com `git status`, incluímos o código e o README com `git add .` e registramos a versão testada com `git commit -m "Concluir biblioteca virtual"`. Para a Aula 9, guardamos a pasta de trabalho com `database/` e `uploads/`. O `.gitignore` mantém o banco e os anexos fora do commit.
