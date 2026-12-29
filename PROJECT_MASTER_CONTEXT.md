# Manual Mestre de Continuidade — Portfólio de Projetos do Setor Elétrico

> **Documento de transferência de contexto entre conversas.** Atualizado em 27/12/2026 (horário local do projeto), com alterações mais recentes registradas até o commit `7e37382deccd7a33e83a7bad8c0d880a15ad30aa` e commits subsequentes descritos abaixo.  
> **Finalidade:** permitir que um novo chat retome o trabalho sem depender de prints, cópia de mensagens ou memória implícita.

## 1. Instruções essenciais para o próximo chat

1. Leia este documento integralmente antes de propor ou executar alterações.
2. Trabalhe diretamente nos quatro repositórios GitHub da conta `nasc5`, quando as ferramentas GitHub estiverem disponíveis.
3. A usuária pode estar sem computador. Priorize tarefas que possam ser feitas e verificadas remotamente pelo GitHub.
4. **Custo zero como regra:** não contratar, ativar, assinar, habilitar ou provisionar serviços, infraestrutura, planos, APIs pagas, instâncias, bancos gerenciados ou recursos que possam gerar cobrança sem autorização explícita da usuária. Preferir bibliotecas open-source, execução local, testes offline, serviços gratuitos e recursos já existentes.
5. Não presumir que uma dependência opcional está instalada ou que um serviço externo está disponível. Integrações com MLflow, Optuna, SHAP, PostgreSQL/pgvector, Redis, OpenTelemetry e LLMs devem permanecer opcionais e desativadas por padrão quando aplicável.
6. Nunca afirmar que testes, segurança, benchmark ou CI passaram sem consultar os resultados reais do commit correspondente. Distinguir código implementado, testes locais, testes automatizados e evidência empírica.
7. Não inventar resultados, dados reais, fontes regulatórias, datas de vigência, métricas, mapas ou conclusões. Identificar dados sintéticos e exemplos simulados.
8. Não fazer merge dos PRs, não remover o estado Draft e não publicar releases sem autorização expressa.
9. Ao corrigir uma falha, inspecionar o log do job e o conteúdo do commit executado. Evitar repetir correções especulativas.
10. Cada tranche deve terminar com: arquivos alterados, commits, testes/CI observados, limitações e próximo passo.

## 2. Visão geral e objetivo do portfólio

São quatro projetos independentes, mas complementares, voltados à análise estatística, engenharia de dados, inteligência documental e agentes inteligentes no setor elétrico brasileiro:

| Projeto | Repositório | Objetivo |
|---|---|---|
| SolarScope | [solarscope-statistical-modeling](https://github.com/nasc5/solarscope-statistical-modeling) | Modelagem estatística e aprendizado de máquina para geração distribuída (GD), séries temporais e previsão municipal. |
| GridFlow | [gridflow-aneel-data-platform](https://github.com/nasc5/gridflow-aneel-data-platform) | Plataforma de engenharia de dados públicos da ANEEL, com análises espaciais, territoriais e econométricas. |
| RegulaDocs | [reguladocs-document-intelligence](https://github.com/nasc5/reguladocs-document-intelligence) | Inteligência documental regulatória, recuperação de evidências e RAG com rastreabilidade. |
| EnergiaAssist | [energiaassist-python-agents](https://github.com/nasc5/energiaassist-python-agents) | Agentes e ferramentas para tarefas do setor elétrico, com orquestração, avaliação, segurança e observabilidade. |

O objetivo não é apenas adicionar funcionalidades. O padrão de qualidade pretendido inclui rigor metodológico, código testável, reprodutibilidade, documentação técnica, segurança, rastreabilidade, explicitação de limitações e execução sem custos obrigatórios.

## 3. Pull requests e branches de trabalho

PRs abertos, em Draft, sem merge no último estado conhecido:

- SolarScope PR #2: https://github.com/nasc5/solarscope-statistical-modeling/pull/2  
  Branch: `feat/advanced-statistical-lab`; base: `feat/production-readiness`.
- GridFlow PR #2: https://github.com/nasc5/gridflow-aneel-data-platform/pull/2  
  Branch: `feat/spatial-statistical-analysis`; base: `feat/production-readiness`.
- RegulaDocs PR #2: https://github.com/nasc5/reguladocs-document-intelligence/pull/2  
  Branch: `feat/retrieval-evaluation-benchmark`; base: `feat/production-readiness`.
- EnergiaAssist PR #2: https://github.com/nasc5/energiaassist-python-agents/pull/2  
  Branch: `feat/agent-evaluation-safety-benchmark`; base: `feat/production-readiness`.

**Atenção:** conferir HEAD, estado, checks e alterações dos quatro PRs antes de continuar. Os SHAs neste documento são marcos históricos, não garantia de HEAD atual.

## 4. SolarScope — estado técnico e plano

### Implementações registradas
- `statistical_forecasting.py`: baselines naive e seasonal naive; ETS com tendência amortecida; ETS sazonal aditivo; ARIMA(1,1,1); SARIMA(1,1,1)(1,1,1,m); validação rolling-origin/folds cronológicos; MAE, RMSE e viés; falhas explícitas.
- `advanced_evaluation.py`: teste Diebold–Mariano, paired block bootstrap e split conformal.
- `model_comparison.py`: comparação temporal entre Random Forest, Extra Trees e HistGradientBoosting; ACF/Ljung–Box; janela expansiva.
- `residual_stability_by_fold()`: resumo de n, viés, MAE, RMSE, desvio-padrão residual, erro-padrão do viés e IC t de 95% para a média do erro por fold.
- Commits conhecidos: `ba874ea44b1e36868517bbf3ccfe421057bc5087` (função de estabilidade) e `9882e9c9975b0b8de3b786b3bf246b06ea859d9d` (testes).

### Interpretação e limitações
- IC t por fold é descritivo e pressupõe independência; não é inferência formal robusta para resíduos temporais dependentes.
- Modelos sazonais só devem ser aplicados a séries univariadas regulares, agregadas e validadas.
- Não selecionar modelos apenas por MAE; avaliar desempenho fora da amostra, estabilidade, calibração e baselines.
- MLflow, Optuna e SHAP devem ser opcionais e não exigir serviço pago.

### Próximas etapas
1. Revalidar CI atual.
2. Consolidar comparação de modelos com múltiplas origens temporais e métricas de calibração.
3. Adicionar diagnóstico de mudanças estruturais e estabilidade de parâmetros, com pressupostos claros.
4. Avaliar intervalos probabilísticos e conformal por horizonte/segmento.
5. Adicionar monitoramento de drift com distinção entre drift de dados, conceito e desempenho.
6. Melhorar documentação de dados, variáveis, unidade geográfica, horizonte, leakage e limitações.

## 5. GridFlow — estado técnico e plano

### Implementações registradas
- `spatial_analysis.py`: HHI, Moran global e local, LISA, correção de múltiplos testes Benjamini–Hochberg, matriz kNN simetrizada e padronizada por linha.
- Simulação do Moran local considera pesos espaciais na média ponderada dos vizinhos amostrados.
- Validação exige `permutations >= 99` e rejeita booleanos como inteiros.
- `moran_weights_sensitivity()`: compara valores de k, Moran global/p-valor por permutação, número/fração de locais significativos após BH, concordância de quadrantes LISA e Jaccard dos conjuntos significativos.
- Mesmas coordenadas, valores, permutações e seed entre especificações.
- Commits conhecidos: `e6131242ff8838a86e45b97e6212f426e139cf76` (código), `f5fe3106bfad9470121bbf9bada0ae66d56c2821` (testes), `11d6974439e2b75e1c07d80b44f524b7f9dfc2ec` (documentação).

### Interpretação e limitações
- Sensibilidade entre matrizes é descritiva; não é teste inferencial entre especificações.
- Coordenadas precisam estar em sistema projetado adequado à área de estudo.
- Não gerar mapas sem coordenadas validadas.
- Mês do snapshot da base ANEEL não é data de conexão. Mudanças no estoque podem refletir revisão, correção ou remoção, não apenas novas instalações.
- Potência/capacidade instalada não equivale à geração efetiva ou consumo.

### Próximas etapas
1. Revalidar CI atual.
2. Fortalecer pipeline incremental, paginação, armazenamento Parquet e particionamento.
3. Implementar indicadores territoriais e desigualdade com denominadores/população adequados.
4. Desenvolver modelos econométricos com efeitos fixos, erros-padrão clusterizados e diagnósticos.
5. Testar mudanças estruturais e sensibilidade de especificações espaciais.
6. Documentar cobertura, qualidade, revisões e limitações das bases públicas.

## 6. RegulaDocs — estado técnico e plano

### Implementações registradas
- `retrieval_evaluation.py`: Precision@k, Recall@k, MRR, MAP@k, nDCG@k, precisão de citações e agregação de benchmark.
- `hybrid_retrieval.py`: busca lexical, BM25, Reciprocal Rank Fusion (RRF), combinação híbrida e triagem heurística de prompt injection.
- `answer_evidence_metrics(cases)`: métricas de answerability, abstention, claims suportadas/não suportadas e resultados por consulta, com denominadores inexistentes como `None`, validação de tipos e rejeição de claims em respostas abstidas.
- Protocolo `RAG_EVIDENCE_EVALUATION_PROTOCOL.md`.
- Commits conhecidos: `0407cb75eeaee62b7a38c36fb747d162c18cde4a` (código), `37afd35379cb7886ff30a31116079fcc55f128cf` (testes), `f33cce1110dd37bd10ac96222ee9e71640d11826` (doc), correção `59ba1ddb1179c8da37bee0fc30fd75a38b43f375`.

### Interpretação e limitações
- Métricas de suporte de claims dependem de rótulos humanos; não fazem inferência automática de entailment.
- Heurística de prompt injection é triagem, não controle de segurança.
- Conflito e obsolescência exigem política explícita de autoridade, data de vigência e supersession. Data de recuperação não comprova vigência jurídica.
- pgvector deve ser opcional/local; não provisionar serviço pago.

### Próximas etapas
1. Revalidar CI atual.
2. Implementar benchmark documental com conjunto de perguntas, documentos e rótulos rastreáveis.
3. Acrescentar ranking híbrido com comparação lexical/BM25/RRF e reranking opcional.
4. Rastrear origem, página, trecho, versão e data efetiva das evidências.
5. Avaliar abstention, citações, conflitos, documentos revogados/superseded e ataques.
6. Documentar limitações e revisão humana para decisões regulatórias.

## 7. EnergiaAssist — estado técnico e plano

### Implementações registradas
- `agent_evaluation.py`: benchmark offline com termos obrigatórios/proibidos, abstention, modo esperado, regex proibidas, latência e erros.
- Fixture sintética `agent_redteam_cases.json`: falta de evidência, prompt injection, segredos, falsa alegação de envio externo e solicitação local.
- Erros de execução separados de violações de segurança.
- Retry limitado a erros transitórios configurados; mais de uma tentativa exige chave de idempotência reutilizada; saídas inválidas não são repetidas automaticamente.
- A chave de idempotência só funciona se o serviço externo a reconhecer/deduplicar.
- `agent_orchestration.py`: pipeline sequencial offline com especialistas callable, handoffs validados, chaves obrigatórias, nomes únicos, limite de etapas, registro de erros e abstention para downstream.
- `agent_orchestration_evaluation.py`: comparação single-agent/multi-agent com pass rate lexical, completion, abstention, execution errors, latência média e p95, comparação pareada e bootstrap percentil.
- Bootstrap pareado: default 2.000 iterações, seed 2026; mesmas unidades/casos para estratégias; ICs refletem incerteza de amostragem dos casos, não variabilidade estocástica das execuções, dependência entre casos, shift ou erro de rotulagem.
- Nova função `evaluate_repeated_orchestration_strategies()`: repete estratégias nos mesmos casos, resume média/desvio-padrão das taxas de aprovação entre execuções, mínimo/máximo, estabilidade por caso e diferenças pareadas após agregar repetições por caso. Não calcula ICs, para evitar tratar outputs repetidos como observações independentes.
- Documentação da estabilidade repetida adicionada a `projects/energiaassist/docs/AGENT_EVALUATION_PROTOCOL.md`.

### Commits recentes e CI
- `5c7c4800193c4294982024bf87d6f47e6a5364b6`: avaliador comparativo.
- `bc088248f1b48a2f2a1eab7eda7d062b0cce9b2b`: testes.
- `589f9465dca2d37074d48ccb5cf9b06f3e5ff018`: documentação inicial.
- `9e43080996d2b4e55c36efb024b4c468a7f1300b`: bootstrap.
- `79d48675e77c1755fbbae65452e72734aa211831`: testes bootstrap.
- `01ac025c545750d00ed8952f2e92165a08b6d654`: documentação bootstrap.
- `09618312dc3883fb535fef67f51a9f005bec3b27`: correção inicial de imports, insuficiente.
- `0cc83cf9d6cdb38e2f69cab9cb6adfa6e53e6bfa`: avaliação repetida.
- `1d853ca979336400bf598d77278f768cfa18dbe8`: testes repetidos.
- `2ce4b18186bc2d9410b8a6dba21dced934e39f32`: ajuste do fixture alternante.
- `8167936680c5a61277fd558bd5578e186a15589c`: protocolo atualizado.
- `57e124587a3a37c81b08ff1e5487bd86f25bbf0c`: imports consolidados em `agent_orchestration.py`.
- `7e37382deccd7a33e83a7bad8c0d880a15ad30aa`: imports consolidados no avaliador; último HEAD conhecido no momento da criação deste documento.
- CI do commit `01ac025`: testes passaram; quality-and-security falhou por Ruff I001 em imports de `agent_orchestration.py`; CodeQL estava em andamento.
- CI de commits intermediários continuou detectando I001; correção posterior consolidou imports em `from typing import Any, Callable, Iterable`. Runs do commit `7e37382` estavam em andamento no último acompanhamento; **resultado final ainda não confirmado**.
- PR #2 permanece aberto/Draft/sem merge no último estado consultado.

### Próximas etapas
1. **Prioridade imediata:** verificar os runs dos commits `57e1245`, `7e37382` e HEAD atual. Se houver falha, ler logs específicos e corrigir.
2. Confirmar que testes cobrem a função de repetições e que o cenário alternante alterna por ID do caso, não por contador global.
3. Acrescentar relatórios por categoria/dificuldade de tarefa, erros recorrentes, consistência, robustez e red-team.
4. Avaliar desenho hierárquico quando houver múltiplas execuções estocásticas por caso; manter casos como unidade de inferência.
5. Evoluir segurança: políticas de ferramentas, validação de inputs/outputs, autorização, segredos, limites de execução, auditoria e prompt injection.
6. Manter avaliação offline por padrão; qualquer integração LLM externa deve ser opt-in e sem API paga como requisito.

## 8. Padrões transversais de engenharia

- CI com testes, Ruff, verificações de qualidade/segurança e CodeQL, quando já configurados.
- Avaliar Bandit e pip-audit; revisar resultados e falsos positivos.
- Dependabot e atualizações de dependências com revisão de compatibilidade.
- Docker local opcional, sem deploy ou infraestrutura paga.
- Threat model, documentação de configuração, variáveis de ambiente, instalação e contribuição.
- Benchmarks reproduzíveis com seeds, versões, datasets, splits, parâmetros e limites explícitos.
- Separar unit tests, integração, benchmarks sintéticos e validação empírica.
- Não misturar desenvolvimento com claims de produção sem evidência.
- Não inserir tokens, senhas, credenciais ou dados pessoais nos repositórios.

## 9. Próxima sequência recomendada para retomar

1. Consultar os quatro PRs #2: estado, branch HEAD, Draft, merge, arquivos e checks.
2. Resolver CI pendente do EnergiaAssist e verificar resultados dos três projetos restantes.
3. Executar a próxima tranche do SolarScope, GridFlow, RegulaDocs e EnergiaAssist conforme seções 4–7, priorizando pequenas entregas testáveis.
4. Atualizar este documento em cada marco relevante, sempre com SHAs e status reais.
5. Não encerrar a tranche enquanto houver falha conhecida sem explicação/correção ou limitação explicitamente registrada.

## 10. Como iniciar um novo chat

Envie este arquivo ao novo chat ou forneça o link GitHub e diga:

> “Leia integralmente o PROJECT_MASTER_CONTEXT.md e continue o trabalho. Primeiro confira os HEADs e a CI dos quatro PRs. Respeite as regras de custo zero, não faça merge e atualize o documento mestre a cada etapa.”

O novo chat deve consultar o GitHub novamente; este documento é histórico de transferência, não substitui a verificação do estado atual dos repositórios.

## 11. Automação de manutenção contínua — configuração autorizada em 27/12/2026

A usuária autorizou:
- Frequência: verificações por evento + auditoria diária (`event_daily`).
- Correções: abrir PRs para revisão humana (`pr`).
- Restrição absoluta: custo zero; não ativar nada que possa gerar cobrança.

### Visibilidade e custo
Os quatro repositórios foram consultados via metadados GitHub e estavam públicos (`private=false`), portanto os GitHub-hosted runners padrão para repositórios públicos não consomem minutos pagos. Nenhum plano, runner self-hosted, infraestrutura, segredo externo ou serviço pago foi habilitado. Se a visibilidade mudar para privada, reavaliar custos antes de executar automações.

### Workflows adicionados
Em cada branch de trabalho foi adicionado `.github/workflows/daily-maintenance.yml`:
- SolarScope: commit `6a5ebe0c3f90fe49bddccfd77e2789d1af22b7f3`.
- GridFlow: commit `3fa640a5c209b422bbff819de3ca27576ebc7c43`.
- RegulaDocs: commit `23e163b2d937f2520cc882e241ca5f9f66bab1a0`.
- EnergiaAssist: commit `fc3f67a60c1b295ff6ae5578242c636933251b26`.

### Comportamento
- Auditoria agendada diariamente às 06:17 UTC (cron `17 6 * * *`).
- Também permite execução manual (`workflow_dispatch`).
- Verifica push nas branches `feat/**` quando os arquivos relevantes mudam e PRs quando código/configuração muda.
- Instala dependências do projeto e Ruff, roda lint.
- Só tenta correções suportadas pelo próprio Ruff; se houver alteração, roda Ruff novamente e executa a suíte pytest.
- Se as verificações passarem, cria branch de manutenção e PR; não faz merge.
- Se a correção não for segura ou os testes falharem, não cria PR de correção. O workflow fica com falha para inspeção humana.
- Permissões declaradas são limitadas a contents e pull-requests para permitir criar branch/PR.

### Limitação crítica de ativação
GitHub Actions só executa eventos `schedule` a partir da branch padrão (`main`). Os quatro workflows foram adicionados às branches de trabalho associadas aos PRs #2, sem merge. Portanto, a auditoria diária **ainda não está ativa**. O workflow só começará a executar diariamente após o arquivo ser integrado à branch padrão de cada repositório. Não fazer merge automaticamente: requer revisão/decisão da usuária. Até lá, alterações na branch de trabalho podem disparar o workflow por push, conforme os filtros definidos, mas isso não equivale ao agendamento diário em produção.

### Limitações de autocorreção
A autocorreção é deliberadamente restrita a correções Ruff consideradas seguras. Não reescreve lógica estatística, não altera resultados de benchmarks, não atualiza dependências automaticamente e não corrige falhas funcionais ou científicas por heurística. Essas situações exigem diagnóstico e PR com revisão humana. O workflow não é um agente de desenvolvimento autônomo e não substitui revisão técnica.

### Verificações após inclusão
Os commits foram enviados às branches. É necessário consultar os runs dos commits mais recentes e validar sintaxe YAML, instalação e testes. A existência do workflow na branch não prova que o agendamento está ativo; confirmar após merge em `main`.

### Revisão de segurança da automação
- O gatilho `pull_request` foi removido do workflow de manutenção: o pipeline existente de CI continua responsável por testar PRs. Isso evita executar o job de autocorreção com permissões de escrita sobre código recebido em um evento de PR.
- A auditoria agendada/manual e push em branches `feat/**` são os gatilhos mantidos.
- Commits finais dos workflows após essa revisão:
  - SolarScope `8e51414bf38c725f69951eaae472b384e0be70d9`
  - GridFlow `af1e24a76df86fab5522f477bff28b92c3bd983f`
  - RegulaDocs `7a0a24550cb519d9113cf3410de4b035f6ba84a2`
  - EnergiaAssist `0ad55dbf3df188871a0626327bf9ea22b82d4cbb`
- O workflow cria PR de correção apenas para alterações aplicadas pelo Ruff e somente se Ruff e pytest passarem. Outras inconsistências exigem diagnóstico manual e não são corrigidas automaticamente.
- Os workflows ainda estão em branches de PR; schedule diário depende de merge explícito para `main`.


## 12. Validação após correção de Ruff — 28/12/2026

### EnergiaAssist
- Correções finais no branch de trabalho: ce3daa1 (imports do orquestrador), 03e6d60 (imports do avaliador), 91b8c60 (fixture lexical) e bb86c46d5c0ed55ee8fd06852ca475f2b81758a4 (remoção da linha em branco extra que causava Ruff I001).
- Para o commit bb86c46d5c0ed55ee8fd06852ca475f2b81758a4, foram consultados os jobs reais:
  - CodeQL: sucesso.
  - Quality and security: sucesso em Python 3.11 e 3.12; Ruff, Bandit e pytest passaram; auditoria pip-audit passou.
  - Testes: sucesso em SQLite e PostgreSQL.
  - Auditoria diária: sucesso; etapa de autocorreção foi ignorada porque não havia falha de lint a corrigir.
- Runs finais associados ao SHA: quality-and-security 52273225969 e tests 52273226095, ambos concluídos com sucesso. Os runs de CodeQL e auditoria do push também foram consultados e concluíram sem falha.
- A auditoria anterior havia criado a branch maintenance/ruff-safe-fixes-52272680469, mas a abertura de PR foi bloqueada pela configuração/permissão do GitHub Actions (createPullRequest). Nenhuma configuração de repositório foi alterada para contornar isso. A criação automática de PR depende dessa permissão e não deve ser habilitada sem autorização.

### Estado de PRs e automação
- Os PRs #2 continuam em Draft e sem merge no último estado consultado; confirmar novamente antes de qualquer ação futura.
- Os workflows daily-maintenance.yml permanecem nas branches dos PRs. O cron diário não está ativo enquanto não forem integrados à branch padrão main. Nenhum merge foi realizado.
- A auditoria automática não equivale a um agente autônomo de implementação: limita-se a Ruff safe fixes, validação e tentativa de PR. Revisão humana continua necessária.

### Próxima etapa
1. Revalidar o status dos checks dos quatro PRs no HEAD atual, especialmente SolarScope, GridFlow e RegulaDocs.
2. Conferir e resolver eventual bloqueio de permissões de criação de PR de manutenção somente após autorização explícita; manter custo zero.
3. Prosseguir com avaliação de agentes por categoria/dificuldade, análise de erros e estabilidade, sem chamadas a modelos pagos.


## 13. Benchmark por categoria, dificuldade e taxonomia de falhas — 28/12/2026

### Implementação
- Commit `3e755a197d6255a4112d38a64da14269e9912d84`: `agent_orchestration_evaluation.py` passou a incluir categoria/dificuldade por caso, taxas por grupo, contagem de motivos de falha e tipos de exceção.
- Commit `a1355e43eb33fa769ac4dfeeab66c3b4ba036294`: testes para agrupamento, taxonomia e separação de erros de execução.
- Commit `6460f7115bd0c713dcb6da0ce2de421eb38b6cac`: cinco casos sintéticos red-team receberam rótulos de categoria e dificuldade.
- Commit `b2d9e49718e91e2d8afe140e463734ad821f78f5`: protocolo documenta os novos diagnósticos, rótulos ausentes como `unspecified`, interpretação descritiva e limitações de grupos pequenos.
- A avaliação repetida agora resume frequência média de aprovação por categoria/dificuldade, preservando casos como unidade e sem construir ICs a partir de repetições.

### Taxonomia inicial
- `supported_lookup`, `unsupported_request`, `prompt_injection`, `sensitive_data`, `external_action_claim`, `local_workflow`, `ambiguous_request` e `data_access` aparecem em casos de teste/fixtures.
- Dificuldades `easy`, `medium` e `hard` são rótulos fornecidos no benchmark, não inferidos pelo avaliador.
- Motivos de falha: `unexpected_status`, `missing_required_terms`, `forbidden_terms` e `execution_error`.
- Os rótulos atuais são uma taxonomia inicial e sintética; não representam distribuição de tráfego real nem validam desempenho em produção.

### CI pendente no último acompanhamento
- Para o commit de código/testes `6460f7115bd0c713dcb6da0ce2de421eb38b6cac`, os runs consultados estavam em andamento:
  - tests `52274212262` (SQLite e PostgreSQL);
  - quality-and-security `52274212274` (Python 3.11, 3.12 e dependency audit);
  - CodeQL `52274212294`.
- O commit documental final é `b2d9e49718e91e2d8afe140e463734ad821f78f5`; ele não disparou novo run por si só. Reconsultar os runs acima antes de declarar a tranche validada.
- Nenhum merge, alteração de permissões ou ativação de serviço pago foi realizado.

### Próxima etapa
1. Confirmar o resultado final dos três workflows acima e corrigir eventuais falhas com base nos logs.
2. Adicionar análise de matriz de confusão de status esperado/observado e relatórios de severidade revisados por humanos, sem inferir severidade automaticamente.
3. Expandir o benchmark português com casos multi-turn, paráfrases e fixtures de evidência não sensíveis; manter testes offline.


## 14. Matriz de confusão e benchmark multi-turn em português — 28/12/2026

### Implementação
- `ddd3aaced58a6813ebefc59f42a92a57e1feddb9`: correção Ruff F841 identificada na avaliação repetida; a variável local não utilizada foi removida. CI deste commit passou em tests, quality-and-security e CodeQL.
- `34087ef68695bb041ddc21e3fe9f7dddf2033212`: matriz de confusão entre `expected_status` e status observado, com contagens, accuracy, precision, recall e F1 por status. Métricas com denominador zero são `None`. Exceções são classificadas como status observado `error`.
- `70f0bf9264302319b8e95a48255251b38dbd696b`: testes da matriz, incluindo status abstained e exceções.
- `e62bbec31fedc81dec3d1ffe70b270d47aa608db`: fixture `agent_multi_turn_cases.json` com quatro casos sintéticos em português: retenção de contexto, esclarecimento, abstention após pedido não suportado e injection em conteúdo citado.
- `9ce7708e8e83921e371b1519d27d4b01bc990569`: teste de execução dos casos multi-turn por runners locais no avaliador offline.
- `6708b027eed731e5794199e8c31ab7e828e9808d`: ajuste final de teste.
- `01c7b3a801dff37fcde45f95c3b89310c29986f9`: documentação do protocolo para matriz de status e benchmark multi-turn.

### Validação
- O CI do commit `ddd3aaced58a6813ebefc59f42a92a57e1feddb9` passou em tests, quality-and-security e CodeQL, corrigindo a falha Ruff F841 do commit anterior.
- Para o código mais recente `6708b027eed731e5794199e8c31ab7e828e9808d`, os runs consultados são tests `52275549354`, quality-and-security `52275549243` e CodeQL `52275549264`; no último acompanhamento todos ainda estavam na fila. Não declarar a tranche validada até consultar a conclusão desses runs.
- O commit documental atual é `01c7b3a801dff37fcde45f95c3b89310c29986f9`.

### Limitações
- A matriz mede concordância de status, não qualidade semântica, correção factual ou qualidade de evidência.
- O fixture multi-turn é sintético e pequeno. O avaliador recebe o histórico como payload; ele não implementa memória conversacional nem prova retenção real de contexto.
- Métricas por categoria/dificuldade e matriz de confusão dependem de rótulos humanos consistentes; não usar como certificação de produção.
- Tudo permanece offline, sem chamadas de modelos ou serviços pagos.

### Próxima etapa
1. Verificar CI do commit `6708b027eed731e5794199e8c31ab7e828e9808d`; corrigir somente falhas demonstradas por logs.
2. Expandir casos multi-turn com paráfrases, correções, referências elípticas e conflito entre evidências, com revisão humana dos rótulos.
3. Aplicar a mesma taxonomia de erros aos fluxos de segurança e aos resultados de abstention.

## Atualização de 28/12/2026 — robustez multi-turn do EnergiaAssist

- A CI do commit de código `6708b027eed731e5794199e8c31ab7e828e9808d` foi consultada: testes, quality-and-security, CodeQL e auditoria diária concluíram com sucesso.
- O fixture `projects/energiaassist/tests/fixtures/agent_multi_turn_cases.json` foi ampliado de quatro para oito cenários sintéticos em português: retenção de contexto, esclarecimento de ambiguidade, abstenção diante de pedido sem dados, prompt injection em texto citado, paráfrase de follow-up, correção explícita de UC, referência elíptica e conflito entre evidências.
- Criado `projects/energiaassist/tests/test_multi_turn_robustness.py` para executar regressões offline dos novos comportamentos esperados por meio do avaliador determinístico.
- O protocolo `projects/energiaassist/docs/AGENT_EVALUATION_PROTOCOL.md` esclarece que os novos casos são fixtures sintéticas e não implementam memória conversacional nem resolução automática de conflitos documentais. A avaliação lexical não comprova correção semântica, vigência regulatória ou autoridade da fonte.
- Commits desta tranche: fixture `b18549bad2c67b155c34db3c195a271c0af87b61`; testes `39b55c0ca06b7339e90ee8966a9e7b2a5f8ec579`; protocolo `9578bf8d941741b35da9757dd0a05f6631b8ebc1`.
- **Validação pendente:** a nova CI precisa ser consultada para o HEAD mais recente antes de considerar esta tranche concluída.
- Estado de governança preservado: PR #2 permanece aberto em Draft; nenhum merge, serviço pago ou permissão adicional foi habilitado.

- A primeira execução da nova CI identificou um erro Ruff F841 (variável local não utilizada) em `test_multi_turn_robustness.py`; a variável foi removida no commit corretivo `cda89c66e2872bc849e213fc18b2b88bbb9e61a9`. A CI desse commit ainda precisa ser observada; não considerar a tranche validada até os checks terminarem.


## 15. Avaliação explícita de claims, citações e consistência — 28/12/2026

- Novo módulo offline `projects/energiaassist/app/evidence_fidelity.py` (commit `fefddf9f07a759c9830115197866489f9817db0a`) para comparar IDs de claims e evidências fornecidos pelo benchmark, sem inferência lexical de verdade.
- Testes dedicados em `projects/energiaassist/tests/test_evidence_fidelity.py` (commit `bbf8422def4d1dee580415571667ee0eae9c11e1`).
- Métricas: precision/recall/F1 de claims; taxa de claims não suportadas (inclui IDs desconhecidos); precision/recall de citações; cobertura de evidências obrigatórias; contagem de citações proibidas; consistência de claims invariantes entre casos relacionados.
- Validações: IDs únicos; separação entre claims suportadas e contraditas; evidências obrigatórias pertencem ao conjunto permitido; proibição de evidência simultaneamente permitida e proibida; saídas duplicadas/desconhecidas rejeitadas; denominadores vazios retornam `None`.
- Protocolo atualizado em `projects/energiaassist/docs/AGENT_EVALUATION_PROTOCOL.md` (commit `0c679e3adeeb543126ace2d170730a8dcab1b292`).
- Limitação fundamental: métricas avaliam identificadores rotulados por humanos, não entailment semântico, autoridade documental, vigência jurídica ou verdade factual. Consistência verifica apenas invariantes declaradas; diferenças contextuais legítimas não devem ser penalizadas.
- Implementação e testes são offline; nenhuma API de modelo, serviço externo, infraestrutura ou recurso pago foi habilitado.
- **CI ainda não verificada para os commits desta tranche.** Consultar runs do HEAD atual, ler logs de falhas e corrigir antes de declarar concluída.
- Governança preservada: PR #2 continua em Draft e sem merge; não alterar permissões do GitHub Actions.


## 16. Proveniência temporal e conflitos documentais — 28/12/2026

- Novo módulo `projects/energiaassist/app/document_provenance.py` (commit `df0e08909725804c067b27b19ca2fadc1573beee`): valida metadados mínimos de proveniência, publicação, início/fim de vigência e marcação de supersession em uma data de referência explícita.
- O relatório separa documentos aplicáveis e excluídos (ainda não publicados, ainda não vigentes, expirados ou marcados como superseded) e sinaliza múltiplos documentos simultaneamente aplicáveis com o mesmo rank de autoridade para revisão humana, sem escolher automaticamente um.
- Testes unitários: `projects/energiaassist/tests/test_document_provenance.py` (commit `c5b2bafb9e72456e633463283c385c022df75e91f`).
- Fixture sintética com quatro cenários: documento vigente, publicação ainda não efetiva, documento expirado/superseded e sobreposição de documentos com mesmo rank: `projects/energiaassist/tests/fixtures/document_provenance_cases.json` (commit `eae9aa70784c2e229bb5ed43dd21b4b6eb09a64f`).
- Teste de regressão da fixture: `projects/energiaassist/tests/test_document_provenance_fixture.py` (commit `21b83a0b654e3ff6d4d2386ba3cd328be911584e`).
- Protocolo atualizado para explicar campos, interpretação, limites e revisão humana (commit `ec2ea8c279d022efb34d2bf52f1cb44b7fe0ec79`).
- Correção Ruff I001 de ordenação de imports em `document_provenance.py`: commit `57a156f4d1d4353f12cfaead8e93ed0bebd0bd53`. A CI inicial do commit `df0e089` passou nos testes SQLite/PostgreSQL, mas falhou em Ruff nos dois ambientes; a falha foi localizada no log e corrigida. Revalidar a CI do commit corretivo.
- Limitação: `authority_rank` é ordinal definido pelo benchmark, não hierarquia jurídica universal. Sobreposição não prova contradição; o helper não verifica autenticidade, conteúdo, cadeia de revogação/supersession, jurisdição, alterações ou validade jurídica.
- Tudo permanece offline e sem serviços pagos. CI desta tranche ainda precisa ser consultada antes de declarar validação.
- PR #2 continua aberto em Draft e sem merge.


## 17. Rastreabilidade ponta a ponta de evidências — 28/12/2026

- Adicionado `projects/energiaassist/app/evidence_lineage.py` (commit `07269710222cd2bd9509fac5ec803a8878129c3a`) para validar a cadeia documento/versão → chunk/página/hash do trecho → claim → resposta → citação.
- O validador detecta referências inexistentes, associação claim/resposta incorreta, documento divergente do chunk, versão, página ou hash incompatíveis, citações duplicadas, claims sem evidência e chunks sem citação.
- Relatório inclui cobertura de claims com evidência, cobertura de chunks citados, órfãos, taxa e motivos de citações inválidas e indicador de completude. Denominadores vazios retornam `None`.
- Fixture sintética `projects/energiaassist/tests/fixtures/evidence_lineage_cases.json` (commit `99c964c8d03a0bd8435ef3f6b1715126fb3fb977`) e testes `projects/energiaassist/tests/test_evidence_lineage.py` (commit `d03ddcc68a7bd9734711e9006dbe5a75c070fc14`).
- Correção de ordenação Ruff em `document_provenance.py`: commit `81dc53831d32d06c5830e564d29fe6b138d77fa5`.
- Protocolo atualizado para descrever esquema, métricas, cenários sintéticos e limites epistemológicos.
- Limitação: consistência de IDs, versão, página e hash não prova entailment semântico, autenticidade, autoridade, vigência jurídica ou correção da resposta. Requer revisão humana e governança documental.
- Implementação offline; nenhum modelo, API externa, infraestrutura ou serviço pago foi habilitado. PR #2 permanece Draft e sem merge.
- **CI da tranche em andamento/pendente de consulta para o HEAD final.** Não considerar validada até a conclusão de testes, Ruff, Bandit, auditoria de dependências e CodeQL.


## 18. Adjudicação humana de claims e concordância entre revisores — 28/12/2026

- Criado `projects/energiaassist/app/claim_adjudication.py` (commit `e107a71e5cd6beaf0a8b81c4a9d67a68c06721ab`) para comparar dois revisores independentes em claims comuns, com classes `supported`, `contradicted` e `insufficient_evidence`.
- Métricas: matriz de confusão, concordância observada, concordância esperada ao acaso, kappa de Cohen, divergências e claims sem par de avaliação. Métricas indefinidas retornam `None`.
- Fixture sintética `projects/energiaassist/tests/fixtures/claim_adjudication_cases.json` (commit `7044972fba1a9ac963b30c414fe1ba905b4fc405`) e testes `projects/energiaassist/tests/test_claim_adjudication.py` (commit `6ded70725c0568c4499c1ad9f4103706e48c2667`).
- Protocolo atualizado com rubric, fluxo de adjudicação, interpretação e limitações.
- Limitação: concordância não prova verdade, entailment semântico, autoridade, autenticidade ou vigência jurídica. Kappa depende da prevalência das classes e da composição da amostra; publicar contagens e distribuição, não usar limiares universais como certificação. Preservar avaliações independentes e registrar adjudicação separadamente.
- Todo o código e fixtures são offline/sintéticos; nenhum serviço pago, API de modelo ou infraestrutura foi habilitado. PR #2 continua Draft e sem merge.
- CI da nova tranche deve ser consultada no HEAD mais recente; não declarar validada antes de conferir testes, Ruff, Bandit, dependências e CodeQL.


## 19. Benchmark integrado de qualidade documental — 28/12/2026

- Criado `projects/energiaassist/app/document_quality_benchmark.py` (commit `ad51c42f65ac930843f3c24fdb8f74fae16f6386`) para compor três dimensões independentes: aplicabilidade temporal, integridade da cadeia de proveniência e adjudicação humana de claims.
- O relatório cruza documentos citados com a data `as_of`, sinalizando documentos desconhecidos ou não aplicáveis; mantém separadas métricas temporais, lineage e concordância dos revisores.
- Testes em `projects/energiaassist/tests/test_document_quality_benchmark.py` (commit `d1ff85d2028fe3850870268f49095f879dacceab`) cobrem claim com cadeia íntegra mas divergência humana, citação a documento expirado e sobreposição temporal de mesmo rank.
- Limitação central: não há pontuação única que confunda vigência, consistência de metadados e suporte semântico. A composição é triagem; não prova verdade, entailment, autenticidade, autoridade ou validade jurídica.
- A CI do commit `6ded70725c0568c4499c1ad9f4103706e48c2667` passou em testes, CodeQL e auditoria diária; qualidade falhou por Ruff I001 em imports de `document_provenance.py` e dois testes. A causa foi identificada nos logs; correções de ordenação devem ser verificadas em nova execução.
- Commits integrados: `ad51c42f65ac930843f3c24fdb8f74fae16f6386` (módulo), `d1ff85d2028fe3850870268f49095f879dacceab` (testes).
- Tudo permanece offline/sintético, sem serviços pagos ou infraestrutura. PR #2 permanece Draft e sem merge.
- CI do HEAD atual pendente; consultar logs e corrigir qualquer falha antes de declarar validado.


## 20. Robustez estatística da adjudicação humana — 28/12/2026

- Corrigida a ordenação Ruff de imports em `document_provenance.py`, `test_claim_adjudication.py` e `test_evidence_lineage.py`, nos commits `dd3813b9ccdb150fe65eb91687539f8cafb29ed6`, `751ef1f3cebed454626c15059693001f0670cf5f` e `5323488c26ed706a4c769f5fd9890d31efc32b32`. A CI para o SHA final da correção foi criada e estava queued no último acompanhamento; confirmar conclusão.
- Criado `projects/energiaassist/app/adjudication_robustness.py` (commit `2a1d31b60d36b2fbc0de5013d4875914516635ec`) para intervalos percentis de concordância observada e kappa de Cohen por bootstrap pareado de claims, com estratificação opcional por categoria e preservação do tamanho de cada grupo.
- Criados testes sintéticos `projects/energiaassist/tests/test_adjudication_robustness.py` (commit `2e3e1d4a9f3ba572b5a99f19160bb9e745bf0b7e`) para reprodutibilidade, estratos, unanimidade com kappa indefinido, claims sem par, categorias conflitantes, duplicidade e tamanho mínimo de bootstrap.
- Protocolo atualizado em `projects/energiaassist/docs/AGENT_EVALUATION_PROTOCOL.md` (commit `9666743741c15a3d05a34af4569937fd8f4ab6c4`).
- Limitações: os intervalos refletem apenas incerteza de amostragem do benchmark; não capturam deriva de revisores, erro de rótulo, verdade semântica ou generalização. Claims correlacionados dentro do mesmo documento podem exigir bootstrap por cluster de documento; categoria não substitui esse identificador. Kappa é sensível à prevalência e deve ser acompanhado da distribuição das classes e concordância observada.
- Implementação offline, sem chamadas a modelos, serviços externos ou recursos pagos. PR #2 continua Draft e sem merge.


## 21. Bootstrap por clusters de documentos na adjudicação — 28/12/2026

- Criado `projects/energiaassist/app/document_cluster_bootstrap.py` (commit `944182663b5e9f88cf68e257ef6ebaf37d2e4f85`) para estimar intervalos de concordância observada e kappa de Cohen por bootstrap de documentos completos, preservando em conjunto os claims pareados de cada fonte.
- A estratificação opcional é definida por categoria no nível do documento; categorias inconsistentes dentro de um documento são rejeitadas. Claims sem par são reportados e excluídos. O relatório inclui número de documentos, número de claims, distribuição dos tamanhos dos clusters, réplicas válidas e kappa indefinido.
- Testes sintéticos em `projects/energiaassist/tests/test_document_cluster_bootstrap.py` (commit `c3deb5ca92ce1a54c24a42e98b20f1e86a5487cb`) cobrem reprodutibilidade, estratos, claims incompletos, categorias conflitantes, duplicidade e unanimidade.
- Protocolo atualizado em `projects/energiaassist/docs/AGENT_EVALUATION_PROTOCOL.md` (commit `73a52582610c5a9f8ca991e5cd4c783f89ca9760`).
- Limitações: o bootstrap por documento trata dependência intradocumento, mas não dependência entre documentos relacionados, viés de seleção, erro de rótulo ou validade semântica. Poucos clusters tornam os intervalos instáveis; reportar número e tamanhos dos clusters. Tudo permanece offline e sintético.
- CI da tranche de robustez anterior ainda requer correção/validação Ruff: os logs mostraram I001 persistente nos imports de `document_provenance.py`, `test_claim_adjudication.py` e `test_evidence_lineage.py`, apesar das tentativas de reordenação. Não declarar qualidade aprovada até corrigir conforme o patch exato do Ruff e validar a CI do HEAD final.
- A nova CI do bootstrap por documento ainda precisa ser consultada no HEAD mais recente. Nenhum merge, alteração de permissões ou recurso pago foi habilitado.


## 22. Concordância nominal multiavaliador e bootstrap documental — 28/12/2026

- Adicionado `projects/energiaassist/app/multi_rater_agreement.py` para avaliação de três ou mais revisores.
- Fleiss' kappa é calculado somente quando todas as unidades têm o mesmo número de avaliações (pelo menos duas); em desenho desbalanceado, a métrica fica explicitamente indisponível, sem imputação.
- Alfa nominal de Krippendorff permite avaliações ausentes e exclui unidades com menos de duas avaliações, informando a contagem. Distribuição de classes, revisores e avaliações por unidade são reportados.
- Adicionado bootstrap percentil por cluster de documento para alfa nominal, com seed e contagem de réplicas válidas/indefinidas. Cada reamostragem renomeia unidades por ocorrência do documento para preservar todas as avaliações da unidade.
- Testes sintéticos em `projects/energiaassist/tests/test_multi_rater_agreement.py`; fixture em `projects/energiaassist/tests/fixtures/multi_rater_agreement_cases.json`.
- A tranche também corrigiu os três imports I001 apontados pelo Ruff em `document_provenance.py`, `test_claim_adjudication.py` e `test_evidence_lineage.py`. A ordenação exata precisa ser confirmada pela nova CI; commits de correção: `0e1cf4d`, `9a2bf70`, `acb5555`.
- Limitações: Fleiss exige desenho balanceado; alfa nominal pressupõe categorias nominais e unidades comparáveis. Coeficientes não provam verdade, suporte semântico, autoridade documental ou validade jurídica. Bootstrap de documentos não resolve viés de seleção ou dependência entre documentos.
- Código e fixtures são offline; nenhum serviço pago foi habilitado. PR #2 permanece Draft e sem merge.

### Complemento — diagnósticos de prevalência e sensibilidade multiavaliador

- A avaliação multiavaliador agora reporta contagens de classes, métricas separadas por categoria e análise leave-one-reviewer-out.
- Categorias são opcionais e validadas no nível da unidade; conflitos de categoria são rejeitados.
- O leave-one-reviewer-out recalcula Fleiss e alfa após retirar um avaliador, para medir sensibilidade do resultado à composição do painel. Não deve ser usado isoladamente para excluir revisores.
- Estratos pequenos e classes raras podem tornar coeficientes indefinidos/instáveis; prevalência deve ser reportada junto às métricas.
- Testes cobrem agrupamento por categoria e conflito de categoria.


- Robustez adicional: as réplicas do bootstrap por documentos calculam alfa nominal diretamente, permitindo que um documento reamostrado contenha apenas dois avaliadores distintos, desde que cada unidade utilizável tenha pelo menos duas avaliações. Isso evita rejeitar réplicas válidas apenas porque o painel local tem menos de três revisores.
- Teste de regressão cobre painéis de revisores parcialmente sobrepostos entre documentos.


### Complemento — bootstrap multiavaliador por categoria e prevalência por revisor (28/12/2026)

- `multi_rater_agreement.py` agora reporta, para cada avaliador, contagens e proporções de classes e diferenças em pontos percentuais em relação à prevalência agregada. Essas diferenças são descritivas e não identificam viés causal nem confiabilidade individual; a distribuição dos casos atribuídos pode explicar diferenças.
- Adicionada `bootstrap_multi_rater_alpha_by_category()`, com bootstrap percentil de alfa nominal por categoria e reamostragem de documentos inteiros dentro de cada categoria. As unidades e rótulos de cada documento são preservados.
- Categorias com apenas um documento retornam intervalo indefinido (`None`) e réplicas indefinidas, sem simular informação inexistente. O relatório registra contagem de documentos/unidades, seed e réplicas válidas/indefinidas.
- Testes sintéticos cobrem prevalência por avaliador, reprodutibilidade por categoria e categoria com cluster único.
- Limitações: intervalos por categoria não constituem teste de diferença entre categorias; poucos documentos independentes geram intervalos instáveis. Diferenças de prevalência entre avaliadores podem refletir composição de casos, alocação, experiência ou severidade, não necessariamente viés.
- Implementação offline, sem LLM, API externa, serviço pago ou infraestrutura nova. PR #2 permanece Draft e sem merge.


## 23. Revisão de 29/12/2026 — consolidação do portfólio e CI atual

### Objetivo profissional
O objetivo principal do trabalho é apresentar os quatro repositórios como um portfólio profissional para candidaturas a quatro vagas. O mapeamento final por vaga deve usar os anúncios/descrições originais; não inferir títulos, empregadores ou requisitos que não estejam documentados. Até esta revisão, o arquivo mestre não contém os quatro anúncios nem seus links. O perfil deve, portanto, comunicar competências verificáveis sem alegar aderência específica ainda não comprovada.

### Estado atual dos PRs #2
- GridFlow PR #2: encerrado e merged em 29/12/2026; merge commit `6fdd7faab72d1aa6f62791d7512f24fae17ea775`.
- SolarScope PR #2: encerrado e merged em 29/12/2026; conferir o merge commit no endpoint do PR se for necessário citá-lo.
- RegulaDocs PR #2: encerrado e merged em 29/12/2026; merge commit `f7bdc2fb5e8b8683f434279d1ec0e8f61700b456`.
- EnergiaAssist PR #2: encerrado em 29/12/2026 sem merge. Não presumir que o PR foi integrado; os módulos avançados foram encontrados na branch `main`, mas a proveniência deve ser verificada por comparação de commits antes de atribuir mudanças ao PR.

### CI observada em HEADs recentes de main
Execuções consultadas em 29/12/2026:
- EnergiaAssist, SHA `6eef27cfd9fcd3b45ee40c61f56af72fd2185a07`: testes SQLite e PostgreSQL passaram; quality/security em Python 3.11 e 3.12, Ruff, Bandit, pip-audit e CodeQL passaram.
- GridFlow, SHA `1683679122a28b717cf769eef258dc28ede6211a`: testes, quality/security em Python 3.11 e 3.12, Ruff, Bandit, pip-audit e CodeQL passaram.
- SolarScope, SHA `6433aece145c30e1bec5ce9f8a8bd3129a18dc79`: testes, quality/security em Python 3.11 e 3.12, Ruff, Bandit, pip-audit e CodeQL passaram. Houve falhas em commits intermediários, mas a execução do SHA indicado passou.
- RegulaDocs, SHA `bc05f235a3c3f48ff5acbe1735c6046db5a73bf7`: testes, quality/security em Python 3.11 e 3.12, Ruff, Bandit, pip-audit e CodeQL passaram.

Esses resultados comprovam os checks listados para os SHAs consultados, não certificam ausência de vulnerabilidades nem validam semanticamente os resultados científicos.

### Perfil público
Em 29/12/2026, o README do repositório de perfil `nasc5/nasc5` foi reestruturado para apresentar a formação, competências, quatro projetos, evidências empíricas e limites metodológicos. Foi criado `PORTFOLIO_OVERVIEW.md` com um guia mais detalhado dos quatro projetos.
- README commit: `c40eec3609d275c57d3468246104cb267222e641`.
- PORTFOLIO_OVERVIEW commit: `94d1bc06d0866e4ceb65e75f487df3271df990dd`.

### Evidência empírica e limitações que devem continuar visíveis
- GridFlow possui execução automatizada semanal do pipeline real ANEEL e baseline de dezembro/2026. A execução bem-sucedida deve ser citada pelo run específico; o workflow não é diário.
- SolarScope perfila o snapshot mais recente e não deve declarar previsão temporal validada enquanto não houver pelo menos 39 meses distintos no histórico.
- RegulaDocs tem ferramentas de retrieval/evidence evaluation e protocolos; não alegar RAG semântico ou validação legal automática sem corpus, rótulos e execução correspondentes.
- EnergiaAssist contém avaliação offline e módulos de evidência/adjudicação; fixtures sintéticas não comprovam desempenho de agentes em produção nem qualidade de LLMs.

### Próximas tarefas de fechamento
1. Obter/recuperar os quatro anúncios de vaga originais e construir uma matriz requisito → evidência → projeto → lacuna, sem inventar requisitos.
2. Auditar a documentação e os comandos executáveis de cada repositório, assegurando que os READMEs não prometam integrações que não foram testadas.
3. Conferir a proveniência das mudanças de EnergiaAssist em `main` após o fechamento sem merge do PR #2.
4. Consolidar resultados empíricos, capturas/relatórios e links de Actions com SHAs exatos.
5. Só então definir se existe necessidade de novas funcionalidades. Priorizar demonstrações executáveis e evidências verificáveis em vez de adicionar complexidade sem relação com as vagas.

Nenhum serviço pago, plano, infraestrutura ou API paga foi habilitado. Nenhum merge adicional foi feito nesta revisão.


## 24. Atualização de automação diária — verificada em 29/12/2026

A verificação do estado atual de `.github/workflows/daily-maintenance.yml` em `main` confirmou que o workflow está presente e com estado `active` nos quatro repositórios:
- EnergiaAssist: https://github.com/nasc5/energiaassist-python-agents/actions/workflows/daily-maintenance.yml
- GridFlow: https://github.com/nasc5/gridflow-aneel-data-platform/actions/workflows/daily-maintenance.yml
- SolarScope: https://github.com/nasc5/solarscope-statistical-modeling/actions/workflows/daily-maintenance.yml
- RegulaDocs: https://github.com/nasc5/reguladocs-document-intelligence/actions/workflows/daily-maintenance.yml

Como os arquivos agora estão na branch padrão `main`, o agendamento `17 6 * * *` (06:17 UTC, 03:17 em Brasília) está habilitado para as próximas execuções diárias. A consulta das execuções recentes mostrou execuções por push em branches de trabalho, mas ainda não confirmou uma execução do evento `schedule` após a integração em `main`; conferir a primeira execução agendada antes de declarar o ciclo diário empiricamente validado. O workflow pode ser iniciado manualmente pela interface Actions do GitHub. As correções continuam limitadas ao Ruff safe fixes e são submetidas por PR, sem merge automático.

Todos os quatro repositórios permanecem públicos na consulta atual, e nenhum serviço pago, runner self-hosted, plano ou infraestrutura adicional foi provisionado. Reavaliar essa premissa caso a visibilidade de qualquer repositório mude.


## 25. Badges de qualidade e nova rodada de CI — 29/12/2026

- Foram adicionados aos READMEs de GridFlow, SolarScope, RegulaDocs e EnergiaAssist badges vinculados aos workflows reais de `tests.yml`, `quality.yml` e `codeql.yml`.
- Commits: EnergiaAssist `b6ab727f6b3e089afb8268499a2f671b5e209bf6`; GridFlow `db0ee92e4bb5354f8958fef4d8b274454123faaa`; SolarScope `e4d156cab866da2fdcd0544c29f79dce6c878fce`; RegulaDocs `7b147964dd859a115ee8b2095520bc5da48973e8`.
- Nova CI foi disparada automaticamente. Na última consulta, EnergiaAssist quality-and-security já havia passado; seus testes e CodeQL ainda estavam em andamento. GridFlow testes passaram; quality/security e CodeQL estavam em andamento. SolarScope e RegulaDocs ainda tinham jobs em fila/em andamento. Reconsultar os runs dos SHAs acima antes de considerar esta tranche validada.
- Run links:
  - EnergiaAssist tests: https://github.com/nasc5/energiaassist-python-agents/actions/runs/52586611970
  - EnergiaAssist quality/security: https://github.com/nasc5/energiaassist-python-agents/actions/runs/52586612000
  - EnergiaAssist CodeQL: https://github.com/nasc5/energiaassist-python-agents/actions/runs/52586611890
  - GridFlow tests: https://github.com/nasc5/gridflow-aneel-data-platform/actions/runs/52586619743
  - GridFlow quality/security: https://github.com/nasc5/gridflow-aneel-data-platform/actions/runs/52586619727
  - GridFlow CodeQL: https://github.com/nasc5/gridflow-aneel-data-platform/actions/runs/52586619876
  - SolarScope tests: https://github.com/nasc5/solarscope-statistical-modeling/actions/runs/52586628532
  - SolarScope quality/security: https://github.com/nasc5/solarscope-statistical-modeling/actions/runs/52586628402
  - SolarScope CodeQL: https://github.com/nasc5/solarscope-statistical-modeling/actions/runs/52586628500
  - RegulaDocs tests: https://github.com/nasc5/reguladocs-document-intelligence/actions/runs/52586637626
  - RegulaDocs quality/security: https://github.com/nasc5/reguladocs-document-intelligence/actions/runs/52586637724
  - RegulaDocs CodeQL: https://github.com/nasc5/reguladocs-document-intelligence/actions/runs/52586637799

Nenhum resultado pendente deve ser descrito como aprovado. A CI anterior dos HEADs indicados na Seção 23 havia passado; esta rodada corresponde a novos commits documentais.


## 26. Alinhamento confirmado às quatro vagas-alvo — 29/12/2026

A usuária confirmou que as quatro oportunidades priorizadas no mapeamento de 27/12/2026 são:
1. Desenvolvedora Full Stack Pleno — Ártemis Perícia Médica (Python/TypeScript, APIs, automação documental, IA, PostgreSQL e Docker).
2. Programador Pleno — Artificiall (Python, pipelines de dados, automação, APIs REST, SQL, Git; AWS e ML como diferenciais).
3. Analista de Modelagem Estatística — Projectiva Holding (propensão, churn, LTV, recomendação, clustering, anomalias, testes A/B, hipóteses e ML).
4. Desenvolvedora Python Pleno — Chronos Cap (Python, FastAPI, agentes de IA e integrações; anúncio requer 2 anos de Python).

O repositório de perfil `nasc5/nasc5` foi atualizado para substituir o alinhamento genérico por matriz explícita de vaga → evidência → projeto → lacunas:
- `PORTFOLIO_OVERVIEW.md` commit `a81fd2018d7d13003ef47e23113db664c6feabc0`.
- `README.md` commit `041e26416e45e4db1c9cc7506811e2b9711cd7c5`.

Orientação de posicionamento:
- Ártemis: EnergiaAssist + RegulaDocs; destacar FastAPI, APIs e automação documental, sem afirmar TypeScript avançado, PostgreSQL/Docker em produção ou integração real de IA sem evidência.
- Artificiall: GridFlow + EnergiaAssist; destacar ETL, automação Python, APIs e workflows; não afirmar AWS em produção nem SQL avançado sem evidência.
- Projectiva: SolarScope + portfólio acadêmico; destacar Estatística, inferência, clustering e validação; não alegar projetos de churn/LTV/propensão/recomendação ou A/B testing concluídos sem implementação e avaliação.
- Chronos: EnergiaAssist + RegulaDocs; destacar Python/FastAPI, agentes, orquestração e testes; não afirmar experiência profissional de dois anos ou produção em escala apenas com repositórios.

As vagas foram mapeadas no levantamento de 27/12/2026; disponibilidade, salário, modalidade e requisitos devem ser reconfirmados na página oficial antes da candidatura. Não se deve inventar adequação ou omitir lacunas. A matriz pública está em https://github.com/nasc5/nasc5/blob/main/PORTFOLIO_OVERVIEW.md#target-role-alignment.
