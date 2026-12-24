"""Vypíše metodu AssemblyWindow._refresh_tree_visibility ze zadaného textu (čte stdin)."""
import ast
import sys

text = sys.stdin.read()
cls = [n for n in ast.parse(text).body if isinstance(n, ast.ClassDef) and n.name == "AssemblyWindow"][0]
m = [n for n in cls.body if isinstance(n, ast.FunctionDef) and n.name == "_refresh_tree_visibility"][0]
lines = text.splitlines()
print(f"# řádky {m.lineno}-{m.end_lineno}")
print("\n".join(lines[m.lineno - 1:m.end_lineno]))
names = sorted({n.attr for n in ast.walk(m) if isinstance(n, ast.Attribute)
                and isinstance(n.value, ast.Name) and n.value.id == "self"})
print("# atributy self.*:", names)
