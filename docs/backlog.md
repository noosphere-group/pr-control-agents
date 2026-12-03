title: Product Backlog - Sistema Multi-Agente PR & QA
tags:

* proyecto/noosphere

* ia/langgraph

* devops/github

* portafolio
  status: en-progreso
  inicio: 2026-12-03
  fecha_objetivo: 2026-12-16
  stack:

* Python 3.12

* LangGraph

* FastAPI

* OpenCode Go API

* GitHub REST API

* Docker / Cloud Run

# Product Backlog: Red de Agentes para Code Review & QA

> **Objetivo del Producto:** Construir un sistema multi-agente autónomo en **LangGraph** conectado a **OpenCode Go** y **GitHub** que revise Pull Requests, valide pruebas/calidad y publique veredictos automáticamente, operando como flujo diario de desarrollo (*dogfooding*) y desplegado en producción a costo \$0.

## Estrategia de Ejecución (AI-Assisted Development)

* **Flujo diario:** Desarrollo acelerado con **OpenCode** en local + commits atómicos siguiendo *Conventional Commits* (`feat:`, `fix:`, `chore:`, `docs:`).

* **Costo \$0:** Uso de tu API Key actual de **OpenCode Go** (modelos Qwen/Kimi/MiniMax) y despliegue en **Cloud Run** con escala a cero (`--min-instances=0`) + respaldo en **GitHub Actions**.

* **Meta de 14 días:** Tener el sistema operativo revisando sus propios PRs y los de **Vortemis** antes de entregar el CV actualizado.

## Épica 1: Fundación del Proyecto y Grafo Multi-Agente (Días 1–3)

*Objetivo: Tener el núcleo de orquestación en LangGraph corriendo en local con salidas estructuradas.*

### US-01: Inicialización de Repositorio y Arquitectura Base

* **Prioridad:** Alta | **Estimación (con IA):** 1.5 horas

* **Descripción:** Como desarrollador, quiero una estructura de proyecto limpia, tipada y desacoplada en la organización `noosphere-group` para escalar los agentes sin deuda técnica.

* **Tareas:**

  * \[ \] Crear repositorio público en la organización (ej. `noosphere-pr-agents`) con `README.md` y `.gitignore` de Python.

  * \[ \] Configurar entorno virtual con `uv` o `poetry` (`langgraph`, `langchain-openai`, `pydantic`, `httpx`, `fastapi`, `uvicorn`, `pytest`).

  * \[ \] Crear estructura de carpetas: `src/agents/`, `src/graph/`, `src/integrations/`, `src/api/`, `tests/`.

  * \[ \] Configurar `.env.example` con variables `OPENCODE_API_KEY`, `OPENCODE_BASE_URL`, `REVIEWER_MODEL`, `QA_MODEL` y `GITHUB_TOKEN`.

* **Criterio de Aceptación:** El proyecto instala dependencias limpiamente y pasa un test inicial (`pytest`) sin errores.

### US-02: Cliente LLM Unificado hacia OpenCode Go

* **Prioridad:** Alta | **Estimación (con IA):** 1 hora

* **Descripción:** Como sistema, necesito conectarme al endpoint compatible con OpenAI de OpenCode Go para asignar distintos modelos según el rol del agente sin costos adicionales.

* **Tareas:**

  * \[ \] Implementar fábrica de modelos en `src/integrations/llm_factory.py` usando `ChatOpenAI`.

  * \[ \] Configurar *Structured Outputs* (`.with_structured_output()`) respaldado por esquemas **Pydantic v2** para garantizar respuestas deterministas (`APPROVED` / `CHANGES_REQUESTED`).

  * \[ \] Agregar manejo de reintentos y timeouts ante latencia de API.

* **Criterio de Aceptación:** Un script de prueba envía un fragmento de código a OpenCode Go y devuelve un objeto Pydantic válido.

### US-03: Diseño e Implementación del Grafo en LangGraph (Reviewer → QA)

* **Prioridad:** Crítica | **Estimación (con IA):** 3 horas

* **Descripción:** Como orquestador, necesito un grafo de estados donde el **Agente Code Reviewer** evalúe el código primero y, solo si aprueba, pase la estafeta al **Agente QA Engineer**.

* **Tareas:**

  * \[ \] Definir `AgentState` en `src/graph/state.py` (diff, archivos modificados, reporte reviewer, reporte QA, veredicto final).

  * \[ \] Crear **Nodo Code Reviewer** (`src/agents/reviewer.py`): detecta bugs, fallos de seguridad, tipado débil y malas prácticas.

  * \[ \] Crear **Nodo QA Engineer** (`src/agents/qa.py`): evalúa cobertura de tests, casos borde (*edge cases*) y sugiere pruebas faltantes.

  * \[ \] Implementar aristas condicionales en `src/graph/workflow.py`: si Reviewer rechaza → corta flujo y reporta; si aprueba → ejecuta QA.

* **Criterio de Aceptación:** Ejecución en CLI local procesando un `git diff` simulado muestra la transición de estados y ambos veredictos en consola.

## Épica 2: Integración con GitHub y Uso Diario (Días 4–7)

*Objetivo: Conectar los agentes a Pull Requests reales y comenzar a usarlos en tu flujo diario.*

### US-04: Cliente Asíncrono para GitHub REST API

* **Prioridad:** Alta | **Estimación (con IA):** 2 horas

* **Descripción:** Como sistema, necesito leer los cambios de un Pull Request y publicar resultados directamente en la conversación del PR.

* **Tareas:**

  * \[ \] Implementar `GitHubClient` en `src/integrations/github_client.py` usando `httpx.AsyncClient`.

  * \[ \] Método `get_pr_diff(repo, pr_number)`: obtiene archivos modificados y parches.

  * \[ \] Método `post_pr_comment(repo, pr_number, body)`: publica reporte consolidado en Markdown limpio.

  * \[ \] Método `set_pr_labels(repo, pr_number, labels)`: gestiona etiquetas (`ai-approved`, `changes-requested`, `needs-tests`).

* **Criterio de Aceptación:** El cliente lee un PR real de prueba y publica un comentario formateado con las etiquetas correspondientes.

### US-05: Automatización vía GitHub Actions (CI Gate)

* **Prioridad:** Alta | **Estimación (con IA):** 1.5 horas

* **Descripción:** Como desarrollador, quiero que cada vez que abra o actualice un PR en el repositorio, mis agentes se ejecuten automáticamente.

* **Tareas:**

  * \[ \] Crear workflow `.github/workflows/ai-pr-review.yml` disparado en eventos `pull_request` (`opened`, `synchronize`).

  * \[ \] Configurar secretos en el repositorio (`OPENCODE_API_KEY`).

  * \[ \] Hacer que el workflow ejecute `pytest` primero y pase el resultado de los tests como contexto al **Agente QA**.

* **Criterio de Aceptación:** Al abrir un PR real en el repositorio del proyecto, el bot comenta automáticamente la revisión de ambos agentes en menos de 2 minutos.

### US-06: CLI Local de Pre-Revisión (Modo Copiloto Diario)

* **Prioridad:** Media | **Estimación (con IA):** 1 hora

* **Descripción:** Como desarrollador, quiero correr la red de agentes contra mi `git diff` local antes de hacer `git push` para corregir errores antes de abrir el PR.

* **Tareas:**

  * \[ \] Crear comando CLI (`python -m src.cli review-local`) que lea `git diff main...HEAD`.

  * \[ \] Imprimir reporte resumen en terminal antes de subir rama.

* **Criterio de Aceptación:** Puedes validar cualquier rama local con un solo comando desde tu terminal/Zed.

## Épica 3: Despliegue en Cloud Run (GCP) y Dogfooding en Vortemis (Días 8–11)

*Objetivo: Tener el servicio vivo en Google Cloud Platform a costo \$0 y aplicarlo a un segundo repositorio real.*

### US-07: Servidor Webhook con FastAPI y Seguridad HMAC

* **Prioridad:** Alta | **Estimación (con IA):** 2 horas

* **Descripción:** Como servicio en la nube, necesito recibir webhooks de GitHub de forma segura y procesar las revisiones en segundo plano.

* **Tareas:**

  * \[ \] Crear aplicación FastAPI en `src/api/main.py` con endpoint `GET /health` y `POST /webhook/github`.

  * \[ \] Validar cabecera `X-Hub-Signature-256` con secreto compartido para evitar peticiones no autorizadas.

  * \[ \] Procesar el grafo con `BackgroundTasks` para responder `202 Accepted` inmediato a GitHub sin timeouts.

* **Criterio de Aceptación:** Webhook probado con payload simulado responde `202` y ejecuta el grafo sin bloquear el servidor.

### US-08: Contenerización y Despliegue en Google Cloud Run (\$0 Cost)

* **Prioridad:** Alta | **Estimación (con IA):** 2.5 horas

* **Descripción:** Como ingeniero, quiero desplegar el servicio en GCP bajo el nivel gratuito permanente para demostrar capacidad de puesta en producción.

* **Tareas:**

  * \[ \] Escribir `Dockerfile` multi-stage ligero basado en `python:3.12-slim` (< 250 MB).

  * \[ \] Configurar presupuesto y alerta en GCP Billing a **\$1.00 USD**.

  * \[ \] Desplegar en Cloud Run con `--min-instances=0`, `--max-instances=1`, `--memory=512Mi` y secretos inyectados.

  * \[ \] Registrar la URL pública `*.run.app/webhook/github` en los Webhooks de la organización en GitHub.

* **Criterio de Aceptación:** Endpoint `/health` público responde `200 OK` y un PR abierto en GitHub dispara la ejecución en Cloud Run.

### US-09: Integración en Repositorio Vortemis (*Dogfooding*)

* **Prioridad:** Media | **Estimación (con IA):** 1.5 horas

* **Descripción:** Como equipo, queremos conectar la red de agentes a **Vortemis** para revisar mejoras reales y generar actividad orgánica verificable.

* **Tareas:**

  * \[ \] Activar el webhook o workflow en el repositorio de **Vortemis**.

  * \[ \] Realizar 2–3 mejoras pequeñas reales en *Vortemis* mediante PRs para dejar evidencia viva del flujo Reviewer → QA → Merge.

* **Criterio de Aceptación:** El historial de PRs de *Vortemis* muestra revisiones reales emitidas por la red de agentes.

## Épica 4: Documentación Técnica y Pulido de Perfil (Días 12–14)

*Objetivo: Dejar el portafolio y el CV listos para revisión técnica.*

### US-10: Documentación de Arquitectura y Evidencia Visual

* **Prioridad:** Alta | **Estimación (con IA):** 1.5 horas

* **Descripción:** Como candidato, quiero que cualquier reclutador o líder técnico entienda el valor y arquitectura del proyecto en 60 segundos al abrir el repositorio.

* **Tareas:**

  * \[ \] Redactar `README.md` profesional con diagrama de arquitectura en **Mermaid** (GitHub → Cloud Run → LangGraph → Reviewer/QA).

  * \[ \] Incluir capturas de pantalla de un PR real siendo rechazado por Reviewer, corregido y aprobado por QA.

  * \[ \] Documentar guía rápida de instalación, variables de entorno y decisiones de diseño.

* **Criterio de Aceptación:** `README.md` renderiza correctamente en GitHub sin enlaces rotos.

### US-11: Curaduría Final de GitHub y Actualización de CV

* **Prioridad:** Crítica | **Estimación (con IA):** 1.5 horas

* **Descripción:** Como candidato, quiero alinear mi perfil de GitHub y mi CV con los proyectos desplegados antes de enviárselo a Alejandro.

* **Tareas:**

  * \[ \] Fijar (Pin) en el perfil personal `Geo052` los repositorios clave (Red de Agentes, Vortemis, automatizaciones).

  * \[ \] Verificar que la insignia de la organización esté visible públicamente.

  * \[ \] Actualizar el CV incorporando este sistema multi-agente desplegado en GCP y enviarlo.

* **Criterio de Aceptación:** Perfil de GitHub, demo en vivo y CV completamente sincronizados.

## Tablero Kanban Rápido (Para seguimiento en Obsidian)

### Backlog / Por Hacer

* \[ \] US-01: Inicialización de Repositorio y Arquitectura Base

* \[ \] US-02: Cliente LLM Unificado hacia OpenCode Go

* \[ \] US-03: Diseño e Implementación del Grafo en LangGraph

* \[ \] US-04: Cliente Asíncrono para GitHub REST API

* \[ \] US-05: Automatización vía GitHub Actions

* \[ \] US-06: CLI Local de Pre-Revisión

* \[ \] US-07: Servidor Webhook con FastAPI y Seguridad HMAC

* \[ \] US-08: Contenerización y Despliegue en Google Cloud Run

* \[ \] US-09: Integración en Repositorio Vortemis

* \[ \] US-10: Documentación de Arquitectura y Evidencia Visual

* \[ \] US-11: Curaduría Final de GitHub y Actualización de CV

### En Progreso

* *(Mover aquí la historia activa del día)*

### Terminado

* \[x\] Creación de organización en GitHub y definición de arquitectura base