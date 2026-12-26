"""Aula prática: organize tarefas simples com Python, sem dependências."""


def criar_tarefa(titulo, minutos):
    """Cria uma tarefa pendente depois de conferir os dados básicos."""
    # strip retira os espaços das pontas. " Ler hoje " vira "Ler hoje", mantendo o espaço interno.
    if not isinstance(titulo, str) or not titulo.strip():
        raise ValueError("O título precisa ser um texto não vazio.")
    if not isinstance(minutos, int) or isinstance(minutos, bool) or minutos <= 0:
        raise ValueError("Os minutos precisam ser um inteiro positivo.")
    return {"titulo": titulo.strip(), "minutos": minutos, "feito": False}


def tarefas_pendentes(tarefas):
    """Devolve apenas tarefas ainda não concluídas, na ordem original."""
    # Com 2 tarefas, sendo uma feita, o resultado contém só a outra.
    return [tarefa for tarefa in tarefas if not tarefa["feito"]]


def concluir_tarefa(tarefas, titulo):
    """Marca como feita a primeira tarefa cujo título corresponde ao pedido."""
    # Se a lista contém "Ler" e "Pausa", concluir "Pausa" altera só esse item.
    for tarefa in tarefas:
        if tarefa["titulo"] == titulo:
            tarefa["feito"] = True
            return True
    return False


def _testes_progressivos():
    """Testes pequenos: cada parte usa a anterior, como um roteiro de estudo."""
    # 1. Dicionários guardam campos relacionados numa única tarefa.
    tarefa = criar_tarefa("Ler", 15)
    assert tarefa == {"titulo": "Ler", "minutos": 15, "feito": False}

    # 2. A lista reúne tarefas; a compreensão filtra só as pendentes.
    lista = [tarefa, criar_tarefa("Pausa", 5)]
    assert len(tarefas_pendentes(lista)) == 2

    # 3. Uma função pode mudar um item e informar se encontrou o alvo.
    assert concluir_tarefa(lista, "Ler") is True
    assert [t["titulo"] for t in tarefas_pendentes(lista)] == ["Pausa"]
    assert concluir_tarefa(lista, "Inexistente") is False

    # 4. Dados inválidos falham de forma clara.
    for titulo, minutos in [(" ", 10), ("Estudar", 0), ("Estudar", 2.5)]:
        try:
            criar_tarefa(titulo, minutos)
        except ValueError:
            pass
        else:
            raise AssertionError("Esperava ValueError para dados inválidos")


if __name__ == "__main__":
    _testes_progressivos()
    exemplo = [criar_tarefa("Estudar Python", 20), criar_tarefa("Alongar", 5)]
    concluir_tarefa(exemplo, "Estudar Python")
    print("Testes da aula passaram.")
    print("Pendentes:", tarefas_pendentes(exemplo))
