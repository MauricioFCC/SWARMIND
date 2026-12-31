"""
Tests para Skill Minifier — SkillMinifier y minify_all_skills.

Cubre:
  - Minificacion de SKILL.md completo
  - Preservacion de frontmatter YAML
  - Compresion de secciones removibles (ejemplos, tutoriales)
  - Compresion de tablas
  - Preservacion de code blocks y checklists
  - Eliminacion de filler words en descripciones
  - Manejo de errores (archivo inexistente)
  - Estadisticas de compresion
  - Funcion batch minify_all_skills
"""


from __future__ import annotations

import pytest

from harness.memory_rag.skill_minifier import SkillMinifier


@pytest.fixture
def minifier() -> SkillMinifier:
    """SkillMinifier con configuracion por defecto."""
    return SkillMinifier()


_SAMPLE_SKILL = """---
name: test-skill
description: "Esta es una funcion que se utiliza para probar el minificador de skills. El proposito de este skill es testear la compresion automatica."
version: 1.0.0
project_agnostic: true
tags:
  - test
  - compression
  - skill
dependencies:
  - python
  - pytest
author: test-author
changelog: |
  ## 1.0.0 - Initial release
  Added all the things
---

# Test Skill

## Proposito
Este skill sirve para probar la minificacion automatica de archivos SKILL.md.

## Usage
Usar con pytest para verificar que el minificador funciona correctamente.

## Ejemplo
```python
from harness.memory_rag.skill_minifier import SkillMinifier
m = SkillMinifier()
result = m.minify(content)
```
Este es un ejemplo basico de como usar el minificador.

## Command
```bash
pytest test_skill_minifier.py -v
```

## Reference
| Name | Type | Description |
|------|------|-------------|
| param1 | string | Primer parametro de ejemplo |
| param2 | int | Segundo parametro con descripcion larga |
| param3 | float | Tercer parametro |
| param4 | bool | Cuarto parametro |
| param5 | list | Quinto parametro extenso |

## Checklist
- [ ] Tarea pendiente con descripcion muy larga para probar la compresion de checklists en el minificador de skills
- [x] Tarea completada

## Appendix
Contenido del apendice que deberia ser eliminado en la minificacion.
"""


@pytest.fixture
def sample_skill() -> str:
    """Contenido de SKILL.md de ejemplo."""
    return _SAMPLE_SKILL


class TestCompressBody:
    """Verifica la compresion del cuerpo del skill."""

    def test_body_vacio_retorna_vacio(self, minifier: SkillMinifier):
        """_compress_body con texto vacio retorna ''."""
        assert minifier._compress_body("") == ""

    def test_body_remueve_todas_lineas_vacias(self, minifier: SkillMinifier):
        r"""_compress_body elimina todas las lineas vacias porque
        la regex ^\s*$ en DECORATIVE_LINES las elimina por completo."""
        body = "Linea 1\n\n\n\nLinea 2"
        result = minifier._compress_body(body)
        # Las lineas vacias se eliminan totalmente
        assert "Linea 1\nLinea 2" in result
        # Solo quedan las dos lineas con contenido
        assert result.count("\n\n") == 0
