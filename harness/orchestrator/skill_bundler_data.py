"""Datos curados de ``skill_bundler``: registry, dominios y keywords.

WHAT: ``SKILL_TO_AGENT``, ``DOMAIN_SKILLS``, ``DOMAIN_KEYWORDS`` y umbrales.
WHY: separar los datos estaticos de la fachada ``skill_bundler`` (SP-18).
WHERE: importado por ``skill_bundler`` y ``skill_bundler_helpers``.
"""

from __future__ import annotations

from pathlib import Path

_SKILL_REGISTRY_PATH = Path(__file__).resolve().parent.parent.parent / ".opencode" / "skills" / "skills_registry.yaml"

#: Similitud Jaccard de tokens del NOMBRE a partir de la cual dos skills se
#: consideran near-duplicates (misma habilidad con nombre variado).
_NEAR_DUPLICATE_THRESHOLD = 0.9

#: Margen relativo por debajo del cual dos dominios se consideran ambiguos
#: (empate cercano) y se desempatan leyendo el cuerpo de los candidatos.
_AMBIGUITY_MARGIN = 0.8

# ---------------------------------------------------------------------------
# Skill to Agent Mapping (SIGMA incidence matrix)
# ---------------------------------------------------------------------------

# Mapa de skills → agente primario que deberia ejecutarlos (matriz SIGMA).
# Cubre TODO el registry (SSOT ``.opencode/skills/skills_registry.yaml``).
# Coherencia de los agentes especializados (valor = agente real de
# ``.opencode/agents/*.md``): skill-engineering→evolve-engineer (evoluciona el
# sistema de skills); reverse-engineering→security-engineer (analisis de
# artefactos con foco defensivo); codebase-comprehension→architect y
# architecture-review→architect (comprension y conformance arquitectonica);
# ads-optimizer→product-manager (optimizacion de campanas/business);
# mcp-security→security-engineer (auditoria OWASP de la capa MCP);
# alpha-mining→alpha-miner (agente dedicado de mineria alpha, ciclo 11.18).
SKILL_TO_AGENT: dict[str, str] = {
    "alpha-research": "scientist",
    "evolve": "evolve",
    "healthtech": "builder",
    "hedgefund": "scientist",
    "legal-doc": "scientist",
    "legal-forensics": "security-engineer",
    "legal-evidence-audit": "guardian",
    "legal-procedure-co": "scientist",
    "legal-drafting-co": "scientist",
    "legal-jurisprudence-co": "scientist",
    "math-doc": "scientist",
    "pos-retail": "builder",
    "quant-trading": "scientist",
    "risk-execution": "guardian",
    "science-doc": "scientist",
    "frontend-uiux": "builder",
    "rust-lang": "builder",
    "architecture": "scientist",
    "data-science": "scientist",
    "security-audit": "guardian",
    "agent-rigor": "guardian",
    "atdd-spec": "builder",
    "behavioral-economics": "scientist",
    "business-strategy": "scientist",
    "communication": "builder",
    "creative-design": "builder",
    "devops-infra": "builder",
    "diagram-design": "builder",
    "education": "scientist",
    "socratic-tutor": "scientist",
    "ethics": "guardian",
    "linguistics": "scientist",
    "physical-sciences": "scientist",
    "process-over-tools": "coordinator",
    "project-management": "builder",
    "psychology": "scientist",
    "risk-intelligence": "scientist",
    "sociology": "scientist",
    "sustainability": "scientist",
    "swarm-release-ops": "builder",
    "skill-engineering": "evolve-engineer",
    "reverse-engineering": "security-engineer",
    "cert-master": "scientist",
    "codebase-comprehension": "architect",
    "architecture-review": "architect",
    "ads-optimizer": "product-manager",
    "mcp-toolkit": "platform-engineer",
    "mcp-security": "security-engineer",
    "alpha-mining": "alpha-miner",
    "frontier-engineering": "coordinator",
}

# Mapa de dominios → skills relevantes. Cubre TODO el registry (SSOT) para que
# ninguna skill quede inalcanzable por keyword. "general" es el fallback de
# detect_domain (no se dispara por keyword, pero sigue siendo un mapeo valido).
DOMAIN_SKILLS: dict[str, list[str]] = {
    "web": ["frontend-uiux", "security-audit", "rust-lang"],
    "api": ["architecture", "rust-lang", "security-audit", "data-science"],
    "data": ["data-science", "alpha-research", "architecture"],
    "frontend": ["frontend-uiux", "security-audit"],
    "backend": ["rust-lang", "architecture", "data-science", "security-audit"],
    "mobile": ["frontend-uiux", "security-audit"],
    "security": ["security-audit", "architecture", "mcp-security"],
    "architecture": ["architecture", "rust-lang"],
    "trading": ["quant-trading", "alpha-research", "risk-execution", "alpha-mining"],
    "research": ["alpha-research", "science-doc", "data-science"],
    "legal": ["legal-doc", "legal-forensics", "legal-evidence-audit",
              "legal-procedure-co", "legal-drafting-co",
              "legal-jurisprudence-co", "science-doc"],
    "health": ["healthtech", "data-science", "security-audit"],
    "retail": ["pos-retail", "frontend-uiux", "security-audit"],
    "devops": ["rust-lang", "security-audit", "devops-infra", "swarm-release-ops"],
    "quality": ["agent-rigor", "atdd-spec", "security-audit"],
    "general": ["architecture", "security-audit", "data-science", "rust-lang"],
    # Dominios añadidos para alcanzar el resto del registry (sincronizacion).
    "meta": ["evolve", "skill-engineering", "frontier-engineering"],
    "academic": ["math-doc", "science-doc"],
    "finance": ["hedgefund"],
    "business": ["business-strategy"],
    "management": ["project-management"],
    "communication": ["communication"],
    "design": ["creative-design", "diagram-design"],
    "psychology": ["psychology"],
    "education": ["education", "cert-master", "socratic-tutor"],
    "ethics": ["ethics"],
    "economics": ["behavioral-economics"],
    "linguistics": ["linguistics"],
    "sociology": ["sociology"],
    "sustainability": ["sustainability"],
    "science": ["physical-sciences"],
    "risk-intelligence": ["risk-intelligence"],
    "ads": ["ads-optimizer"],
    "orchestration": ["process-over-tools"],
    "reverse-engineering": ["reverse-engineering"],
    "codebase-comprehension": ["codebase-comprehension"],
    "architecture-review": ["architecture-review"],
    "tooling": ["mcp-toolkit"],
}

# Palabras clave para deteccion de dominio (por dominio de DOMAIN_SKILLS salvo
# "general", que es el fallback). Las nuevas derivan de las descriptions del SSOT.
DOMAIN_KEYWORDS: dict[str, list[str]] = {
    "web": ["pagina web", "sitio web", "website", "http server"],
    "api": ["api", "endpoint", "graphql", "grpc", "microservice"],
    "data": ["data", "datos", "analisis", "pandas", "sklearn", "numpy", "analytics", "machine learning", "deep learning"],
    "frontend": ["frontend", "react", "vue", "svelte", "angular", "landing page", "componente ui"],
    "backend": ["backend", "server", "database", "servicio backend"],
    "mobile": ["mobile", "app ios", "app android", "react native", "flutter"],
    "security": ["security", "seguridad", "owasp", "autenticacion", "harden"],
    "architecture": ["arquitectura", "ddd", "domain driven", "clean architecture", "hexagonal"],
    "trading": ["trading", "quant", "estrategia trading", "mercado financiero"],
    "research": ["research", "investigacion", "paper", "estudio academico"],
    "legal": ["legal", "juridico", "contrato", "norma legal", "regulacion",
              "jurisprudencia", "linea jurisprudencial", "precedente judicial",
              "demanda judicial", "contestacion de demanda", "tutela",
              "material probatorio", "prueba judicial", "cadena de custodia",
              "forense documental", "termino procesal", "debido proceso",
              "competencia judicial", "recurso de apelacion", "radicado"],
    "health": ["health-record", "salud", "hospital", "paciente", "hipaa"],
    "retail": ["retail", "punto de venta", "pos", "tienda", "inventario", "facturacion"],
    "devops": ["devops", "ci/cd", "deploy", "kubernetes", "docker", "infraestructura"],
    "quality": ["quality gate", "mutation testing", "code review", " QA ", " TDD ", "cobertura"],
    # Triggers de los dominios sincronizados (derivados de las descriptions).
    "meta": ["evolve", "evoluciona", "auto-mejora", "auto mejora", "self-improve", "cognition", "meta-aprendizaje", "skill", "frontmatter", "progressive disclosure", "drift", "lifecycle", "ciclo frontera", "frontera", "estado del arte", "sota", "paper trail"],
    "academic": ["matematicas", "math", "latex", "teorema", "theorem", "demostracion", "ecuacion", "equation", "estadistica", "algebra", "calculo"],
    "finance": ["hedge fund", "fondo", "capital", "mandato", "stop-loss", "asignacion de capital", "institucional", "riesgo-reward"],
    "business": ["dofa", "swot", "porter", "canvas", "plan de negocio", "modelo de negocio", "posicionamiento", "roi", "kpi", "okr"],
    "management": ["scrum", "kanban", "planificacion", "seguimiento", "estimaciones", "stakeholders", "gestion de proyecto", "sprint"],
    "communication": ["escritura ejecutiva", "storytelling", "negociacion", "presentaciones", "liderazgo", "comunicacion persuasiva"],
    "design": ["design thinking", "ideacion", "prototipado", "branding", "brainstorming", "identidad visual", "diagrama", "flowchart", "mermaid", "drawio", "svg", "swimlane", "timeline", "org chart", "state machine"],
    "psychology": ["psicologia", "cognitiva", "organizacional", "comportamiento", "motivacion"],
    "education": ["educativo", "pedagogia", "andragogia", "bloom", "microlearning", "instruccional", "formacion", "ensenanza", "tutor", "socratico", "aprender", "practicar", "preguntas"],
    "ethics": ["etica", "alineamiento", "valores", "filosofia", "sesgo", "marcos eticos"],
    "economics": ["teoria de juegos", "sesgos cognitivos", "heuristicas", "incentivos", "nudges", "economia conductual"],
    "linguistics": ["linguistica", "semiotica", "pragmatica", "analisis del discurso", "lenguaje natural", "nlp"],
    "sociology": ["sociologia", "antropologia", "redes sociales", "cultura digital", "grupos sociales"],
    "sustainability": ["sostenibilidad", "esg", "impacto ambiental", "economia circular", "cambio climatico"],
    "science": ["fisica", "quimica", "biologia", "metodo cientifico", "ciencias naturales", "diseno experimental"],
    "risk-intelligence": ["riesgos emergentes", "cro forum", "geopolitico", "climatico", "escenarios de riesgo"],
    "ads": ["meta ads", "google ads", "campana publicitaria", "publicidad", "conversion", "targeting", "bidding"],
    "orchestration": ["adopcion de herramienta", "adoptar herramienta", "proceso sobre herramienta", "medicion y escalado", "evaluar herramienta"],
    "reverse-engineering": ["ingenieria inversa", "reverse engineering", "decompile", "ghidra", "hopper", "asar", "xrefs"],
    "codebase-comprehension": ["codebase", "onboarding", "repo map", "call graph", "ctags", "hotspots", "blast radius"],
    "architecture-review": ["conformance", "conformance check", "violaciones de capas", "ciclos de imports", "fitness functions", "archguard", "deuda arquitectonica"],
    "tooling": ["mcp", "herramienta", "herramientas", "browser", "scrape", "scraping", "catalogo", "tool selection", "integracion de api"],
}

#: Keywords de testing que agregan seguridad a cualquier dominio.
_TASK_TEST_KEYWORDS: tuple[str, ...] = ("test", "testing", "tests")
#: Keywords que agregan skills de documentacion. Matching por frontera de palabra:
#: "doc" NO matchea "docker" (falso positivo previo por substring).
_TASK_DOC_KEYWORDS: tuple[str, ...] = ("doc", "docs", "documentacion")
#: Skills de documentacion disparadas por `_TASK_DOC_KEYWORDS`.
_TASK_DOC_SKILLS: tuple[str, ...] = ("science-doc", "legal-doc")

#: Skills atadas a un lenguaje/framework: solo se cargan si la tarea menciona
#: el trigger como palabra completa (evita cargar Rust para un endpoint Python).
_LANGUAGE_SKILL_TRIGGERS: dict[str, tuple[str, ...]] = {
    "rust-lang": ("rust", "cargo", "crate", "tokio", "borrow"),
}
