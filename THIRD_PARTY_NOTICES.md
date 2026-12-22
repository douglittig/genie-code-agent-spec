# Avisos de terceiros

Este repositório inclui material de terceiros. As licenças abaixo valem para as partes indicadas; o restante é de autoria própria, sob a licença MIT de [`LICENSE`](LICENSE).

Citações, marcas e logotipos de terceiros continuam dos seus donos.

---

## AgentSpec — MIT License

O workflow de Spec-Driven Development deste repositório nasceu de uma adaptação do [AgentSpec](https://github.com/luanmorenommaciel/agentspec), de Luan Moreno (v2.1, abril/2026): as cinco fases (Brainstorm → Define → Design → Build → Ship), o Iterate, o Clarity Score, o File Manifest e os templates de artefato. O conteúdo foi traduzido para PT-BR e adaptado para o Genie Code.

Arquivos derivados do AgentSpec:

- `sdd-build/SKILL.md`, `sdd-build/BUILD_REPORT_TEMPLATE.md`
- `sdd-ship/SKILL.md`, `sdd-ship/SHIPPED_TEMPLATE.md`
- `sdd-iterate/SKILL.md`
- `sdd-code-reviewer/SKILL.md`

Arquivos com trechos ou estrutura derivados do AgentSpec:

- `sdd-dev-workflow/SKILL.md`, `sdd-dev-workflow/pr-template.md`: trechos do comando `create-pr`
- `sdd-doc/SKILL.md`, `sdd-staff-engineer/SKILL.md`: estrutura dos agentes
- `docs/spec-driven-development.md`: descrição das fases e dos artefatos

```
MIT License

Copyright (c) 2026 AgentSpec Contributors

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

---

## TLC Spec-Driven — CC-BY-4.0 (texto) / MIT (scripts)

Partes do workflow SDD são adaptadas do [TLC Spec-Driven](https://github.com/tech-leads-club/agent-skills) (`tlc-spec-driven` v4.1.0, de Felipe Rodrigues, Tech Leads Club). O texto das skills do Tech Leads Club é licenciado sob [Creative Commons Attribution 4.0 International](https://creativecommons.org/licenses/by/4.0/) (CC-BY-4.0); o código é MIT (Copyright (c) 2026 Tech Leads Club). As ideias foram traduzidas para PT-BR e adaptadas para o Genie Code e para engenharia de dados no Databricks.

Adaptado do TLC Spec-Driven, com mudanças:

- `sdd-workflow/SKILL.md`: tamanho da feature (*auto-sizing*), contrato de execução, raio de ação (*blast radius*, aqui com regras do Databricks) e retomada de sessão.
- `sdd-define/SKILL.md`, `sdd-define/DEFINE_TEMPLATE.md`: critérios EARS (em PT-BR), rubrica de requisitos implícitos (reescrita para dados), gate de fechamento e áreas cinzentas.
- `sdd-po/SKILL.md`, `sdd-po/TASKS_TEMPLATE.md`: task atômica com teste e gate, dependência que só aponta para trás, matriz de testes (*Test Coverage Matrix*), níveis de gate (*Gate Check Commands*), uma prova por critério (*Checks*) e o plano conferido por script antes da aprovação.
- `sdd-design/SKILL.md`, `sdd-design/DESIGN_TEMPLATE.md`: abordagens confirmadas antes dos componentes, análise do que já existe para reaproveitar, regra numa camada que o teste alcança (*where the rules run*), riscos com mitigação, estratégia de erro, componentes e decisões técnicas com o motivo, reescritos para componentes do Databricks.
- `sdd-workflow/PROVAS.md`: formato de prova por critério (`Run`, linha esperada com marcador de passou, prova solta, `Build`), matriz de testes padrão e antipadrões de teste, reescritos para PySpark e bundles. Substitui o `custom-test-generator`, que era derivado do AgentSpec.
- `gates/` (pacote `sdd-gates`): a ideia de gates por script, do gate do plano de tarefas, do `--executar` (aprovações e build verde antes da primeira task) e de testar os gates por mutação. O código foi escrito do zero; as expressões que leem as linhas `Build`, `Run` e `Prova` seguem o formato das linhas `Build`, `Run` e `Proof` do TLC.

---

## Databricks Agent Skills — Databricks License

As skills `databricks-*` e `spark-python-data-source` são cópia do repositório oficial [`databricks/databricks-agent-skills`](https://github.com/databricks/databricks-agent-skills), sincronizada por workflow e não editada à mão. Licença em [`LICENSE-databricks-agent-skills`](LICENSE-databricks-agent-skills) e atribuições em [`NOTICE-databricks-agent-skills`](NOTICE-databricks-agent-skills).

`databricks-python-dev` e `TEMPLATE/` vêm do antigo [`databricks-solutions/ai-dev-kit`](https://github.com/databricks-solutions/ai-dev-kit) (v0.1.14), sob a mesma Databricks License.

---

## Documentação e blog da Databricks

Estes arquivos resumem e traduzem páginas da documentação e do blog da Databricks, citadas no início de cada um. A licença MIT deste repositório não cobre o conteúdo original:

- `docs/agent-skills.md`
- `docs/custom-instructions.md`
- `docs/genie-code-overview.md`
- `docs/mcp-integration.md`
- `docs/pipeline-development.md`
- `docs/tips-and-tricks.md`
