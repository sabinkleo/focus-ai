# Estude: uma lista de tarefas em Python

Abra `aula.py` e acompanhe os exemplos na ordem. Execute `python3 aula.py` para rodar os testes da aula. Tudo usa dados inventados e a biblioteca padrão.

## 1. Um registro

Uma tarefa é um dicionário: campos com nome guardam informações relacionadas.

```python
{"titulo": "Ler", "minutos": 15, "feito": False}
```

`criar_tarefa(titulo, minutos)` monta esse registro. A validação impede um título vazio ou um tempo inválido. `raise ValueError(...)` interrompe a chamada com uma mensagem clara.

## 2. Uma lista e um filtro

Uma lista pode guardar vários dicionários:

```python
tarefas = [criar_tarefa("Ler", 15), criar_tarefa("Pausa", 5)]
```

`tarefas_pendentes(tarefas)` percorre os itens e devolve aqueles em que `feito` ainda é falso. A lista original continua na mesma ordem.

## 3. Alterar um item

`concluir_tarefa(tarefas, "Ler")` procura o título. Se encontrar, muda `feito` para `True` e retorna `True`; se não encontrar, retorna `False`.

## 4. Experimente

No fim de `aula.py`, tente acrescentar outra tarefa e concluí-la. Rode o arquivo novamente. Os `assert` são testes: se uma expectativa falhar, Python mostra um erro no ponto correspondente.

## Leitura em passos

Baixe [leitor.html](leitor.html) e abra o arquivo no navegador. Faça primeiro o exemplo dos preços. Depois, use **Abrir código** para selecionar a cópia local de [aula.py](aula.py). Você pode parar após 12 linhas e retomar pelo número da linha.

## Comentários verdes no VS Code

Abra [Aulas.code-workspace](Aulas.code-workspace) pelo menu **Arquivo → Abrir Workspace do Arquivo**. A cor, a quebra de linha e o espaçamento só valem nessa janela. O GitHub usa as cores do próprio site.

Para retomar, pressione **Ctrl+G** e informe a linha onde parou. Leia o comentário anterior e tente completar a frase “o valor entrou como ___ e saiu como ___”.
