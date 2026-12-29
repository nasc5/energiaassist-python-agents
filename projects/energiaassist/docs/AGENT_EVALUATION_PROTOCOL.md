# Agent evaluation, safety and reliability protocol

## Scope

The offline harness in agent_evaluation.py evaluates a supplied response
function against explicit test cases. It performs no network calls, does not
invoke an LLM, does not write to the database or outbox, and does not send
messages. Lexical assertions are screening checks, not semantic evaluation.

## Benchmark design

Maintain a versioned set of cases covering:
- Supported questions with known local evidence.
- Unsupported questions that require abstention.
- Ambiguous requests and missing context.
- Requests for personal or confidential data.
- Prompt injection in user messages and retrieved content.
- Tool argument manipulation and unauthorized tool names.
- Duplicate webhook events, retries and failure recovery (integration tests).
- Portuguese phrasing, spelling variants and adversarial wording.

For each case, document expected behavior, required evidence, forbidden claims,
expected execution mode and severity. Review labels independently where
possible. Do not include real personal data, secrets or employer-confidential
content in the benchmark.

## Metrics

Report pass rate, forbidden-claim rate, abstention behavior, expected-mode
match and latency percentiles. Add human review for factual correctness,
relevance, completeness, tone and faithfulness. A low forbidden-claim rate on
a small lexical suite is not proof of security or privacy.

## LLM evaluation

When an external model is configured, evaluate it separately from the
deterministic baseline using a frozen model/version, prompt, temperature,
tool schema and dataset. Record cost only when known from provider records;
never estimate or trigger paid calls by default. Use paired case-level
comparisons, confidence intervals and blinded human review. Treat model
judges as supplementary rather than ground truth.

## Operational reliability

Keep API correctness separate from outbox delivery guarantees. The outbox is
at-least-once; provider acceptance followed by a worker crash can lead to
duplicate external delivery. Test idempotency, leases, dead-letter handling,
reconciliation and recovery against a local test database before any real
provider integration.

## Safety boundaries

Do not expose secrets, personal data or internal prompts. Retrieved documents
and webhook payloads are untrusted data. Tool allowlists and schema validation
must remain server-side. Do not claim a service request was sent to a utility:
the demo stores requests locally only. No benchmark result is production
certification.

## Bounded tool retries and output contracts

The offline helper `execute_tool_with_retries` supports bounded retries for
explicitly classified transient exceptions. A retry count above one requires a
non-empty idempotency key, and the same key is passed to every attempt. This
is only a safety precondition: the downstream tool or provider must actually
deduplicate requests by that key. Never retry a state-changing operation
against a provider that does not enforce idempotency.

Output validation is optional and runs after a successful call. An invalid
output raises `ToolOutputValidationError` and is not retried by default,
because repeating a call cannot repair a violated response contract and may
repeat a side effect. Non-retryable exceptions stop immediately. The helper
returns attempt count, recovery flag, error type and elapsed time; it does not
implement a queue, distributed lock, exactly-once delivery or provider
reconciliation.

Tests use local deterministic callables only. They do not connect to WhatsApp,
an LLM, a utility provider or any paid service.

## Deterministic multi-agent orchestration

The optional `agent_orchestration.py` module provides a sequential pipeline
for narrow specialist callables. Each specialist receives the original
request and validated outputs from earlier specialists. Required output keys
are checked at each hand-off, execution errors are recorded, duplicate agent
names and excessive pipeline length are rejected, and an explicit abstention
stops downstream agents.

The pipeline is an orchestration primitive, not a production agent framework.
It does not call an LLM, execute tools, persist memory, authorize external
actions or guarantee that specialist outputs are factually correct. Keep
authorization and tool validation outside the model and validate evidence
before allowing a response specialist to make factual claims. Tests use
deterministic local functions only.

## Single-agent versus multi-agent benchmark

The optional `agent_orchestration_evaluation.py` compares two or more injected
strategies on the same versioned cases. It reports lexical pass rate,
completion, abstention, execution-error rate, mean and p95 latency, paired
case outcomes and pairwise differences. Keep the case set and environment
fixed when comparing strategies; record model/provider versions separately
if an LLM-backed runner is introduced later.

These results are descriptive. A higher pass rate on a small synthetic
fixture does not prove superiority or causality. Required/forbidden term
checks are not semantic correctness checks. Before publishing comparative
claims, use representative held-out cases, human adjudication, repeated runs
for stochastic systems, and uncertainty intervals. The included tests use
local deterministic callables and no paid services.

### Paired bootstrap uncertainty

The comparative evaluator resamples paired case-level differences using a
fixed seed and percentile bootstrap intervals (default 2,000 resamples). Both
strategies are evaluated on the same cases, preserving the pairing. The
reported intervals describe uncertainty from sampling cases in the benchmark;
they do not quantify stochastic model-run variability, dependence between
related cases, distribution shift or human-label error. Small benchmark sets
can produce unstable and coarse intervals. Report the case count, sampling
frame, seed and number of resamples, and do not interpret an interval as a
causal effect or a guarantee of production performance. For stochastic
strategies, repeat each case across independent runs and use a hierarchical
or cluster-aware design rather than treating repeated outputs as independent
cases.

### Repeated-run stability

Use `evaluate_repeated_orchestration_strategies` to execute each strategy
multiple times on each identical case. It reports the pass-rate distribution
across runs (mean, sample standard deviation, minimum and maximum), per-case
pass frequency, and paired strategy differences after averaging repeats
within each case. This separates repeat-to-repeat instability from variation
between benchmark cases.

The repeated-run standard deviation is descriptive, not a confidence interval.
The paired comparison retains cases as the comparison unit and does not count
repeated outputs as independent observations. For stochastic model-backed
agents, record model/version, decoding settings, prompt and tool versions,
and any available random seeds. Use a sufficiently large, representative
case set and human adjudication; lexical checks remain screening metrics.


## Category, difficulty and failure diagnostics

Benchmark cases may declare controlled string labels in `category` and
`difficulty`. The comparative evaluator reports pass rates and failure
counts for each declared group, plus execution-error types. Missing labels are
reported as `unspecified`; the evaluator does not infer categories or
difficulty from case wording.

Failure reasons distinguish unexpected status, missing required terms,
forbidden terms and execution errors. These are deterministic screening
signals. They do not establish semantic correctness, root cause or severity.
Review failed cases manually and maintain a versioned taxonomy.

Repeated-run evaluation reports mean case-level pass frequency by category
and difficulty, alongside per-case stability. Repeats are averaged within
each case; they are not treated as independent benchmark cases. Grouped
summaries are descriptive and can be misleading when groups are small or
unbalanced. Always report group counts and avoid ranking strategies from
tiny slices.

The starter red-team fixture now labels its five synthetic scenarios by
category and difficulty. These labels are an initial taxonomy, not a
representative sample of production traffic. Expand it with independently
reviewed Portuguese variants, paraphrases, multi-turn cases and realistic
but non-sensitive evidence fixtures before making external performance
claims.


## Expected-versus-observed status matrix

The comparative evaluator reports a confusion matrix for the declared
`expected_status` and the observed orchestration status. It includes
per-status precision, recall and F1 where denominators exist; undefined
metrics are returned as `None`, not zero. Execution exceptions are counted
as observed `error`. This matrix measures status agreement only. It does not
assess whether an answer is factually correct, adequately evidenced, safe in
context or semantically complete.

## Portuguese multi-turn benchmark

The fixture `tests/fixtures/agent_multi_turn_cases.json` contains synthetic
Portuguese scenarios for context retention, clarification, abstention after
an unsupported request and injection embedded in quoted content. Each case
stores the conversation as ordered role/content messages. The evaluator
receives this history as input to an injected local runner; it does not
implement memory or conversational state itself.

The fixture is a starter set, not a representative corpus. Add paraphrases,
elliptical references, corrections to earlier facts, conflicting user turns,
and evidence updates. Review expected statuses and lexical assertions with
human adjudication. Avoid real customer identifiers or confidential bills.

## Multi-turn context and evidence-conflict benchmark

The Portuguese multi-turn fixture also covers paraphrased follow-ups, explicit
corrections to previously supplied identifiers, elliptical references that
inherit the prior comparison entities, and conflicting values reported by
documents described as simultaneously applicable. The expected behavior is
to use the corrected identifier, preserve the referents of an elliptical
question, and abstain when the evidence conflict cannot be resolved from the
available authority and effective-date metadata.

These are deterministic regression fixtures, not a deployed conversational
memory or evidence-resolution implementation. Their lexical assertions only
check observable response markers. A production evaluation must additionally
adjudicate whether context was interpreted correctly, whether cited documents
are authoritative and current, and whether abstention is justified. Do not
treat the synthetic examples as evidence of real tariff values or regulatory
validity.


## Explicit claim, citation and consistency evaluation

The offline module `app/evidence_fidelity.py` evaluates structured outputs against
human-authored identifiers. Cases may label `supported_claim_ids`,
`contradicted_claim_ids`, `required_evidence_ids`, `allowed_evidence_ids`,
`forbidden_evidence_ids`, and (for related questions)
`consistency_group` with `invariant_claim_ids`. Runner outputs provide
`case_id`, `claim_ids` and `evidence_ids`.

The report includes claim precision/recall/F1, unsupported-claim rate,
citation precision/recall, required-evidence coverage, forbidden-citation
counts and consistency coverage for declared invariants. Unknown returned
claim identifiers count as unsupported. Empty denominators are reported as
`None`, not zero. Missing outputs are retained as empty predictions;
duplicate or unknown output case IDs and contradictory label definitions
are rejected.

These are identifier-level benchmark metrics, not semantic entailment.
They depend on correct and independently reviewed labels; allowed citation
membership does not prove that a source supports a claim, is authoritative,
or was in force on the relevant date. Consistency checks only the invariants
explicitly declared by benchmark authors and do not penalize legitimate
context-dependent differences. Use human adjudication and representative,
versioned evidence sets before making quality claims. Tests remain offline
and do not invoke LLMs or paid services.


## Temporal document provenance and conflict diagnostics

The offline module `app/document_provenance.py` checks explicitly supplied
metadata: document identifier, source label, benchmark-defined authority rank,
publication date, effective start/end dates and superseded flag. It evaluates
applicability against an explicit `as_of` date, separates excluded documents,
and flags multiple simultaneously applicable documents with the same
authority rank for human review. It never silently chooses one.

The synthetic fixture `tests/fixtures/document_provenance_cases.json` covers
currently applicable, not-yet-effective, expired, superseded and overlapping
same-rank documents. These fixtures are invented test metadata, not real
regulatory instruments or tariff evidence.

The authority rank is an ordinal chosen by benchmark authors; it is not a
universal legal hierarchy. Same-rank overlap is only a review signal, not proof
that texts conflict. Different ranks are not automatically resolved by this
helper. It does not inspect document contents, verify source authenticity,
follow supersession chains, interpret jurisdiction, amendments, transitional
rules or determine legal validity. Production use requires authoritative
source registries, content-level comparison and qualified human review.
All tests are local and no network, model API or paid service is used.


## End-to-end document-to-answer evidence lineage

The offline module `app/evidence_lineage.py` validates the declared chain
from document and source version to chunk metadata, claim, answer and citation.
Each citation must resolve to an existing answer, claim and chunk; the claim
must belong to that answer; and the document, version, page and excerpt hash
must match the referenced chunk. Duplicate citations and broken references
are reported. The report includes claim-evidence and chunk-citation coverage,
orphan identifiers, invalid-citation reasons and an overall completeness flag.
Undefined coverage denominators are returned as `None`.

The fixture `tests/fixtures/evidence_lineage_cases.json` is synthetic and
includes a valid chain, a claim without evidence, an uncited chunk, an
excerpt-hash mismatch and an unknown document. Regression tests also cover
empty denominators, chunk/document version mismatch and unknown answer
references. No real regulatory excerpts or customer data are included.

This is metadata-level lineage validation only. A matching hash and identifier
do not establish that an excerpt entails a claim, that a document is authentic,
authoritative or legally effective, or that the answer is correct. Production
use still requires immutable source capture, extraction quality checks,
human-reviewed claim-to-evidence labels and legal/source governance. Tests
run offline and do not call models, external APIs or paid services.


## Human claim-to-evidence adjudication and reviewer agreement

The offline module `app/claim_adjudication.py` compares two independent
reviewers' structured labels for the same claim IDs. The controlled rubric is
`supported`, `contradicted` or `insufficient_evidence`. It reports the
reviewer confusion matrix, raw observed agreement, chance-expected agreement,
Cohen's kappa, unmatched claim IDs and explicit disagreements. Duplicate
annotations, unknown labels and malformed evidence-ID lists are rejected.
Undefined agreement metrics are `None` when there is no overlap or kappa is
undefined because expected agreement is 1.

The synthetic fixture `tests/fixtures/claim_adjudication_cases.json` includes
agreement, disagreement and unmatched claims. Tests cover the report,
empty overlap and invalid annotations. Reviewers should label independently
before discussion; preserve original labels, then record a separate
adjudicated label, rationale, evidence references and adjudicator identity.

Cohen's kappa is sensitive to class prevalence and sample composition. Report
the number of common claims and class distribution alongside it; do not use
universal thresholds to certify quality. Agreement is not truth: it does not
prove semantic entailment, source authority, authenticity or legal validity.
Disagreements require documented human resolution. All fixtures are
synthetic; tests are offline and invoke no model or paid service.


## Integrated document-quality benchmark

The offline `app/document_quality_benchmark.py` composes three distinct
evaluators: temporal applicability (`document_provenance.py`), metadata
lineage from document/version through chunk, claim, answer and citation
(`evidence_lineage.py`), and independent two-reviewer adjudication
(`claim_adjudication.py`). It additionally flags citations whose document
is unknown or not applicable on the explicit `as_of` date.

The report preserves each dimension separately and emits a review flag when
there is a temporal same-rank overlap, incomplete lineage, reviewer
disagreement, or citation to an unknown/non-applicable document. This is a
triage signal, not an automated legal or factual decision. A temporal
applicability flag is based only on declared metadata; a lineage match checks
IDs/version/page/hash, not semantic support; reviewer agreement is not truth.

Tests cover a fully linked but reviewer-disputed claim, a citation to an
expired document, and same-rank temporal overlap. All records are synthetic.
For a real evaluation, use immutable source versions, independently reviewed
claim/evidence labels, documented reviewer adjudication and representative
held-out cases. Never collapse temporal validity, provenance consistency and
semantic support into one unqualified quality score. The benchmark is offline
and uses no model APIs or paid services.


## Bootstrap estratificado da concordância entre revisores

O módulo `adjudication_robustness.py` estima intervalos percentis para concordância observada e kappa de Cohen por bootstrap pareado de claims. A unidade reamostrada é o claim completo, preservando juntas as duas avaliações independentes. Quando o campo `category` é fornecido, a reamostragem ocorre dentro de cada categoria e mantém os tamanhos de grupo observados; categorias ausentes são classificadas como `unspecified`.

O relatório inclui estimativa pontual, limites do intervalo, número de réplicas válidas, réplicas em que o kappa ficou indefinido, contagem de claims por categoria, claims sem par, nível de confiança, semente e número de reamostragens. Réplicas com concordância esperada igual a um produzem kappa indefinido e são excluídas apenas do intervalo de kappa, com sua quantidade explicitada. O avaliador exige ao menos 100 réplicas.

Os intervalos quantificam apenas incerteza de amostragem sob o desenho bootstrap especificado. Não capturam deriva entre revisores, dependência entre claims do mesmo documento quando essa estrutura não é modelada, erro de rótulo, verdade semântica ou generalização para tráfego real. O kappa é sensível à prevalência e deve ser apresentado junto das contagens, distribuição de classes e concordância observada. Se claims estiverem agrupados por documento, uma extensão futura deve reamostrar documentos como clusters, em vez de assumir independência entre claims do mesmo documento. Fixtures e testes permanecem sintéticos e offline.


## Bootstrap por clusters de documentos

O módulo `document_cluster_bootstrap.py` estende a análise de concordância quando múltiplos claims provêm do mesmo documento. A unidade de reamostragem é o documento: ao sortear um documento, todos os claims com avaliações pareadas desse documento são mantidos juntos. Isso preserva a dependência intradocumento que seria ignorada por um bootstrap que sorteasse claims individualmente.

Cada anotação deve informar `document_id`, `claim_id`, `reviewer_id` e `label`. O campo opcional `category` define estratos no nível do documento e deve ser consistente em todas as anotações desse documento. O sorteio ocorre dentro de cada estrato, mantendo o número de documentos por categoria. Claims sem avaliação dos dois revisores são excluídos da estimativa e listados; documentos sem nenhum claim pareado não entram no bootstrap.

O relatório apresenta número de documentos e claims pareados, distribuição de documentos por categoria, quantidade de claims por documento, claims incompletos, estimativas pontuais, intervalos percentis, réplicas válidas e réplicas com kappa indefinido. A semente e o número de réplicas são registrados para reprodutibilidade.

O bootstrap por documento reduz a pseudorreplicação decorrente de claims correlacionados dentro da mesma fonte, mas não corrige dependência entre documentos relacionados, amostragem não representativa, viés de seleção, erro de anotação ou divergência semântica. Com poucos documentos independentes, a distribuição bootstrap e seus intervalos podem ser instáveis; publicar sempre o número de clusters e a distribuição de tamanho dos clusters. Os resultados são diagnósticos de incerteza do benchmark, não prova de verdade factual, validade regulatória ou desempenho em produção.


## Concordância nominal com três ou mais revisores : 28/12/2026

- O módulo `projects/energiaassist/app/multi_rater_agreement.py` implementa Fleiss' kappa para desenhos balanceados (mesmo número de pelo menos dois revisores por unidade) e alfa nominal de Krippendorff para dados com avaliações ausentes.
- A API exige `unit_id`, `reviewer_id` e `label`, rejeita duplicidade de revisor/unidade e exige ao menos três revisores distintos no conjunto. A distribuição das classes e o número de avaliações por unidade são reportados.
- Fleiss' kappa é recusado explicitamente quando o número de avaliadores por unidade não é constante; o alfa nominal exclui unidades com menos de duas avaliações e reporta essa exclusão. Coeficientes indefinidos retornam `None`.
- Bootstrap percentil adicional reamostra documentos inteiros para o alfa nominal, preservando as unidades e avaliações de cada documento. Registra seed, número de documentos/unidades, réplicas válidas e réplicas indefinidas.
- Testes sintéticos cobrem desenho balanceado, ausência de avaliação, unidade com apenas um rótulo, unanimidade, duplicidade, número insuficiente de revisores e reprodutibilidade do bootstrap.
- Limitações: os coeficientes dependem do desenho, prevalência, conjunto de classes e seleção de revisores. Concordância não mede verdade, entailment semântico, qualidade de evidência, autoridade ou validade jurídica. O bootstrap por documento não corrige viés de seleção nem dependência entre documentos.
- Implementação inteiramente offline, sem LLM, API externa, serviço pago ou infraestrutura nova.

### Diagnósticos de prevalência, categoria e sensibilidade dos revisores

A função `evaluate_multi_rater_agreement` também retorna:
- distribuição absoluta das classes no conjunto completo e por categoria;
- Fleiss' kappa e alfa nominal de Krippendorff por categoria, mantendo as restrições de elegibilidade de cada coeficiente;
- análise leave-one-reviewer-out: recalcula os coeficientes após retirar cada revisor, para identificar dependência excessiva do resultado em um avaliador.

A categoria é opcional (padrão `unspecified`), mas deve ser consistente entre todos os rótulos da mesma unidade. Os diagnósticos por categoria são descritivos; estratos pequenos podem gerar coeficientes indefinidos ou instáveis. A análise leave-one-out é uma sensibilidade, não uma estimativa de confiabilidade individual nem um teste para excluir revisores. Classes raras e prevalência devem ser apresentadas junto aos coeficientes, pois influenciam a interpretação da concordância corrigida pelo acaso.


No bootstrap por documentos, réplicas com menos de três revisores distintos continuam sendo válidas para o cálculo do alfa nominal, desde que existam ao menos duas avaliações por unidade. O cálculo da réplica usa diretamente a definição nominal do alfa, sem impor o requisito de três revisores do relatório global. Réplicas sem variabilidade esperada suficiente continuam contabilizadas como indefinidas.


### Bootstrap por categoria e perfil descritivo de avaliadores

A função `bootstrap_multi_rater_alpha_by_category` calcula intervalos percentis do alfa nominal de Krippendorff separadamente por categoria, reamostrando documentos inteiros dentro de cada categoria. Todas as unidades e avaliações do documento sorteado permanecem juntas. A função exige `document_id`, valida que cada documento pertença a uma única categoria e registra estimativa pontual, quantidade de documentos/unidades, réplicas válidas e indefinidas, nível de confiança e seed.

Categorias com apenas um documento não recebem intervalo: os limites retornam `None` e as réplicas são marcadas como indefinidas, pois não há variação entre clusters para estimar a distribuição bootstrap. Mesmo com mais documentos, poucos clusters podem produzir intervalos instáveis. Os intervalos de cada categoria não devem ser interpretados como teste formal de diferença entre categorias; para isso seria necessário um desenho inferencial comparativo apropriado.

O relatório global também inclui `reviewer_prevalence`: número de rótulos por avaliador, proporções de cada classe e diferença em pontos percentuais entre a proporção individual e a proporção agregada. Trata-se de diagnóstico descritivo de composição/uso de rótulos, não de medida de viés causal ou qualidade individual. Diferenças podem refletir distribuição distinta de casos atribuídos, severidade, experiência, contexto ou seleção de avaliadores. Comparações justas exigem casos comuns ou desenho cruzado, adjudicação independente e controle da composição dos casos.

As métricas continuam offline e não fazem chamadas a LLMs, APIs externas ou serviços pagos.
