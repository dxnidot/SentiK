# Reglas de colaboración Claude ⇄ Copilot CLI

- Claude orquesta: planea, reparte tareas, revisa diffs e integra.
- Copilot CLI programa: ejecuta las tareas acotadas que Claude delega
  (análisis de módulos, pruebas, documentación, refactors pequeños).
- Nunca se delegan a Copilot: manejo de secretos, reescritura o limpieza
  del historial de git, ni `git push`. Esas tareas las hace Claude
  directamente.
- Nunca invocar Copilot con `--allow-all-tools`. Siempre permisos
  explícitos vía `--allow-tool`.
- En los mensajes de commit y en las descripciones de PR no incluyas
  Co-Authored-By, Claude-Session, "Generated with Claude Code" ni
  ninguna otra línea de atribución a una IA.
