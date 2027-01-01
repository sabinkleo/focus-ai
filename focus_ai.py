"""Protótipo local de próximo passo para Focus AI."""

import argparse
import json
import math
import os
import re
import sys
import tempfile
import unicodedata
from contextlib import contextmanager
from datetime import datetime, timezone
from pathlib import Path

DEFAULT_STORE = Path.home() / ".focus-ai" / "tasks.json"


def clean_text(value, label, limit, optional=False):
    if not isinstance(value, str):
        raise ValueError(f"{label} deve ser texto")
    value = value.strip()
    if not value and not optional:
        raise ValueError(f"{label} não pode ficar vazio")
    if len(value) > limit or any(unicodedata.category(c) == "Cc" for c in value):
        raise ValueError(f"{label} deve ter até {limit} caracteres, sem controles")
    return value


def suggestions(intention):
    """Offer deterministic suggestions for human review. Nothing is saved."""
    intention = clean_text(intention, "Intenção", 500)
    first_word = re.match(r"\w+", intention.casefold())
    verb = first_word.group() if first_word else ""
    if verb in {"escrever", "redigir", "enviar", "responder", "revisar"}:
        first = f"Abra um rascunho para “{intention}”."
    elif verb in {"estudar", "ler", "aprender"}:
        first = f"Abra o material de referência para “{intention}”."
    elif verb in {"organizar", "arrumar", "limpar"}:
        first = f"Escolha uma parte pequena para começar “{intention}”."
    else:
        first = f"Identifique o primeiro material ou informação para “{intention}”."
    return [
        first,
        f"Escreva em uma frase o que significa concluir “{intention}”.",
        f"Escolha uma ação de até cinco minutos para “{intention}”.",
    ]


def _now():
    return datetime.now(timezone.utc).isoformat()


def _empty():
    return {"version": 1, "next_id": 1, "tasks": []}


def _unique_object(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Chave duplicada no arquivo local")
        result[key] = value
    return result


def _reject_constant(value):
    raise ValueError("Número inválido no arquivo local")


def _finite_float(value):
    parsed = float(value)
    if not math.isfinite(parsed):
        raise ValueError("Número inválido no arquivo local")
    return parsed


def _validate(data):
    if (not isinstance(data, dict) or type(data.get("version")) is not int
            or data["version"] != 1 or type(data.get("next_id")) is not int
            or data["next_id"] < 1 or not isinstance(data.get("tasks"), list)):
        raise ValueError("Arquivo local inválido ou versão não suportada")
    seen = set()
    for task in data["tasks"]:
        if not isinstance(task, dict):
            raise ValueError("Ciclo inválido no arquivo local")
        task_id = task.get("id")
        if type(task_id) is not int or task_id < 1 or task_id in seen:
            raise ValueError("Identificador inválido ou duplicado")
        seen.add(task_id)
        clean_text(task.get("intention"), "Intenção", 500)
        clean_text(task.get("step"), "Passo", 300)
        clean_text(task.get("context"), "Contexto", 1000, optional=True)
        for key in ("created_at", "closed_at"):
            value = task.get(key)
            if key == "closed_at" and value is None and key in task:
                continue
            try:
                parsed = datetime.fromisoformat(value)
                if parsed.tzinfo is None:
                    raise ValueError
            except (TypeError, ValueError):
                raise ValueError("Data inválida no arquivo local") from None
    if seen and data["next_id"] <= max(seen):
        raise ValueError("Próximo identificador inválido no arquivo local")
    return data


class Store:
    def __init__(self, path):
        self.path = Path(path).expanduser()

    def read(self):
        if self.path.is_symlink():
            raise ValueError("O arquivo local não pode ser um link simbólico")
        try:
            with self.path.open(encoding="utf-8") as stream:
                return _validate(json.load(stream, object_pairs_hook=_unique_object,
                                           parse_constant=_reject_constant,
                                           parse_float=_finite_float))
        except FileNotFoundError:
            return _empty()

    @contextmanager
    def _lock(self):
        self.path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
        lock = self.path.with_name(self.path.name + ".lock")
        try:
            descriptor = os.open(lock, os.O_CREAT | os.O_EXCL | os.O_WRONLY, 0o600)
        except FileExistsError:
            raise ValueError(f"Arquivo em uso. Confira a trava {lock}") from None
        os.close(descriptor)
        try:
            yield
        finally:
            lock.unlink(missing_ok=True)

    def _write(self, data):
        _validate(data)
        descriptor, name = tempfile.mkstemp(prefix=".focus-", dir=self.path.parent)
        try:
            with os.fdopen(descriptor, "w", encoding="utf-8") as stream:
                json.dump(data, stream, ensure_ascii=False, indent=2)
                stream.write("\n")
                stream.flush()
                os.fsync(stream.fileno())
            os.replace(name, self.path)
        finally:
            Path(name).unlink(missing_ok=True)

    def change(self, operation):
        with self._lock():
            data = self.read()
            result = operation(data)
            self._write(data)
            return result

    def add(self, intention, step, context=""):
        intention = clean_text(intention, "Intenção", 500)
        step = clean_text(step, "Passo", 300)
        context = clean_text(context, "Contexto", 1000, optional=True)

        def operation(data):
            task = {
                "id": data["next_id"], "intention": intention, "step": step,
                "context": context, "created_at": _now(), "closed_at": None,
            }
            data["next_id"] += 1
            data["tasks"].append(task)
            return task

        return self.change(operation)

    def update(self, task_id, **fields):
        limits = {"intention": 500, "step": 300, "context": 1000}
        if not fields or fields.keys() - limits.keys():
            raise ValueError("Informe ao menos uma alteração válida")
        values = {
            key: clean_text(value, key, limits[key], optional=(key == "context"))
            for key, value in fields.items()
        }

        def operation(data):
            task = _find(data, task_id)
            task.update(values)
            return task

        return self.change(operation)

    def set_closed(self, task_id, closed):
        def operation(data):
            task = _find(data, task_id)
            if closed and task["closed_at"] is None:
                task["closed_at"] = _now()
            elif not closed:
                task["closed_at"] = None
            return task

        return self.change(operation)

    def delete(self, task_id):
        def operation(data):
            task = _find(data, task_id)
            data["tasks"].remove(task)

        self.change(operation)


def _find(data, task_id):
    for task in data["tasks"]:
        if task["id"] == task_id:
            return task
    raise ValueError(f"Ciclo {task_id} não encontrado")


def display(task):
    status = "fechado" if task["closed_at"] else "aberto"
    lines = [f'{task["id"]} [{status}] {task["intention"]}', f'  Passo: {task["step"]}']
    if task["context"]:
        lines.append(f'  Contexto: {task["context"]}')
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--store", type=Path, default=DEFAULT_STORE,
                        help="arquivo JSON local (padrão ~/.focus-ai/tasks.json)")
    commands = parser.add_subparsers(dest="command", required=True)
    suggest = commands.add_parser("suggest", help="sugerir passos sem salvar")
    suggest.add_argument("intention")
    add = commands.add_parser("add", help="salvar um ciclo após revisar o passo")
    add.add_argument("intention")
    add.add_argument("--step", required=True)
    add.add_argument("--context", default="")
    listing = commands.add_parser("list", help="listar ciclos")
    listing.add_argument("--all", action="store_true")
    commands.add_parser("next", help="mostrar o ciclo aberto mais antigo")
    update = commands.add_parser("update", help="revisar um ciclo")
    update.add_argument("id", type=int)
    update.add_argument("--intention")
    update.add_argument("--step")
    update.add_argument("--context")
    for name in ("done", "reopen", "delete"):
        sub = commands.add_parser(name)
        sub.add_argument("id", type=int)
        if name == "delete":
            sub.add_argument("--yes", action="store_true", required=True,
                             help="confirmar exclusão permanente do ciclo")
    args = parser.parse_args(argv)
    store = Store(args.store)
    try:
        if args.command == "suggest":
            for index, step in enumerate(suggestions(args.intention), 1):
                print(f"{index}. {step}")
        elif args.command == "add":
            print(display(store.add(args.intention, args.step, args.context)))
        elif args.command in {"list", "next"}:
            tasks = store.read()["tasks"]
            if args.command == "next":
                tasks = sorted((task for task in tasks if task["closed_at"] is None),
                               key=lambda task: task["id"])[:1]
            elif not args.all:
                tasks = [task for task in tasks if task["closed_at"] is None]
            print("\n".join(display(task) for task in tasks) if tasks else "Nenhum ciclo.")
        elif args.command == "update":
            fields = {key: getattr(args, key) for key in ("intention", "step", "context")
                      if getattr(args, key) is not None}
            print(display(store.update(args.id, **fields)))
        elif args.command in {"done", "reopen"}:
            print(display(store.set_closed(args.id, args.command == "done")))
        else:
            store.delete(args.id)
            print(f"Ciclo {args.id} excluído.")
    except (OSError, UnicodeError, ValueError) as exc:
        print(f"Erro: {exc}", file=sys.stderr)
        return 2
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
