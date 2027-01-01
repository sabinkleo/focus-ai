# Focus AI

> **Status: conceito em exploração.** Há um protótipo local de próximo passo para testar o fluxo.

## A ideia

Ferramentas de produtividade costumam ser desenhadas para cérebros que
funcionam de forma linear: planejar, lembrar, executar, fechar. Para
quem tem TDAH, o gargalo raramente é falta de vontade — é fricção:
começar, manter o fio, lembrar do próximo passo e, principalmente,
**fechar** o que foi começado.

O Focus AI explora como uma IA pode reduzir essa fricção em vez de
cobrar disciplina: transformar intenções vagas em próximos passos
pequenos, guardar o contexto para a pessoa não precisar segurar tudo
na cabeça e ajudar a encerrar ciclos abertos.

## Princípios

- **Menos fricção, mais fechamento** — o sucesso é terminar, não
  acumular listas.
- **Privacidade primeiro** — dados sobre atenção e saúde mental são
  sensíveis; local-first sempre que possível.
- **Sem promessa terapêutica** — isto não é tratamento, diagnóstico
  nem substitui acompanhamento profissional.
- **Revisão humana** — a IA sugere e organiza; quem decide é a pessoa.

## Protótipo local

Requer Python 3.10 ou superior. Não há dependências externas. As sugestões usam regras simples em português e podem ser editadas antes de salvar. O protótipo não usa um modelo de IA nem envia dados pela rede.

```sh
python focus_ai.py suggest "Escrever relatório"
python focus_ai.py add "Escrever relatório" --step "Abrir o rascunho" --context "Prazo sexta"
python focus_ai.py next
python focus_ai.py update 1 --step "Revisar o primeiro parágrafo"
python focus_ai.py done 1
python focus_ai.py list --all
python focus_ai.py reopen 1
python focus_ai.py delete 1 --yes
python -m unittest -v
```

`next` mostra o ciclo aberto de menor identificador. `suggest` não grava nada. `delete` remove o ciclo do arquivo local após a confirmação explícita `--yes`.

Por padrão, os ciclos são gravados em `~/.focus-ai/tasks.json`. Para usar outro arquivo, informe `--store CAMINHO` antes do comando. Os dados ficam em JSON sem criptografia. Proteja o dispositivo e evite incluir informações sensíveis desnecessárias. Em sistemas POSIX, arquivos novos são criados com acesso restrito ao usuário. A exclusão não garante apagamento seguro de cópias ou backups.

Gravações usam arquivo temporário e trava local. Se o processo for interrompido e a trava permanecer, confirme que não há outra instância em execução antes de remover o arquivo `tasks.json.lock`. Arquivos inválidos são recusados sem sobrescrita.

## Roadmap de discovery

- [ ] Definir o problema com precisão: qual momento do dia quebra?
- [ ] Conversar com pessoas com TDAH sobre o que já tentaram
- [x] Protótipo mínimo de um único fluxo (ex.: "próximo passo")
- [ ] Métrica de sucesso: ciclos fechados, não tempo de tela

## Licença

MIT — veja [LICENSE](LICENSE).
