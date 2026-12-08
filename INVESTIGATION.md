# Decisão de projeto

Investigação anterior à implementação. A referência publicada e a ponta de main resolviam para 0fd6c8529ef41f29503ee7a6d3f9ab0cd6f3886a. Comparamos cinco problemas em escala ordinal 1–5, nesta ordem: originalidade da aplicação proposta, complexidade, utilidade, viabilidade nesta versão, interesse científico e uso da linguagem. São juízos de desenho, sem pretensão bibliométrica.

| Problema | Perfil | Obstáculo decisivo |
|---|---|---|
| Reconstruir a semântica de séries históricas a partir de manuais incompatíveis | 4/5/5/5/5/5 | Um contador que volta a zero pode significar reinício, volta modular ou perda de medida. A ambiguidade pode aparecer pela primeira vez no último intervalo. Permite localizar uma pergunta experimental e testar escolhas contra outra fonte. Selecionado. |
| Reconciliar dois grafos de proveniência de experimentos | 4/5/4/3/5/4 | Identidades sem chave natural e equivalência de transformações exigem forte oráculo externo. PROV oferece vocabulário, mas deixa a interpretação do domínio ao produtor. |
| Sintetizar reparos semânticos para migração de esquemas analíticos | 3/5/5/3/4/5 | Renomeações têm suporte em formatos com field IDs. Faltaria um corpus com verdade independente para mudanças de população e denominador. |
| Planejar reexecução mínima de pipelines científicos com dependências implícitas | 4/5/4/3/4/4 | Um escalonador determinístico resolve a parte explícita. Demonstrar dependências ocultas exigiria rastrear ambientes de muitas ferramentas. |
| Interpretar cláusulas de embargo para liberar produtos de dados | 2/3/4/4/3/4 | Risco de terminar como filtro de permissões, e a validação jurídica independente ficaria indisponível. |
 
## Inventário técnico da release

Examinamos declarações e expressões em ath-syntax, etapas e diagnósticos em ath-check, cálculo de limites e custos, geração de schemas e GBNF em ath-grammar, hashes canônicos em ath-codex, execução ARX, adaptador TCP, ligações HTTP/MCP, journaling, WAL e retomada. A CLI inclui check, grammar, hash, run, emit-py, replay, verify-journal, contract-report, grant, sign, recover, resume e supervise. A listagem mecânica completa da CLI acompanha o projeto em evidence/athc-help.txt.

A superfície oferece ADTs, listas limitadas, intervalos e rótulos, match, quantificação, iteração limitada, aritmética inteira, infer/sample/refine, retry/keeping, capacidades, contratos requires, orçamento de tokens/dólares/tempo, atomic com recuperação e compensação, await, commit, chaves lineares, reconciliação e transferência. O runtime inclui provedores scripted, masked e OpenAI-compatible, host remoto, ledger de concessões, assinaturas, âncoras, derivação HMAC de chaves, gravação de tráfego e retomada por fita. A emissão Python é uma segunda implementação. O CEE acrescenta monitoramento segundo manifesto, contratos de rotas e canais autorizados; a arquitetura de cofre segregado está congelada. CEE e um host TCP arbitrário são incompatíveis na CLI. O desenho aqui usa o segundo para escrever no armazenamento local.

As provas Lean cobrem objetos distintos: núcleo tipado, modelo de fluxo, protocolos de saga e chave, fronteiras e confinamento. A referência de garantias e o histórico do F₂ explicitam hipóteses e a falta de uma prova de equivalência geral da tradução. Os benchmarks M1, AgentDojo, orçamento e replay medem cenários concretos. Os trabalhos anteriores de triagem e Λgent-01 já exploram aprovação, idempotência e recuperação. O que investigamos aqui é a ligação entre incerteza semântica observável e visibilidade transacional de uma série derivada.

## Literatura e comparadores

- OpenTelemetry explicita temporalidade delta/cumulativa, pontos de reinício, início desconhecido e sobreposição. Nosso domínio é um lote discreto de observações inteiras, com o mesmo contador lógico durante um par. [Metrics Data Model](https://opentelemetry.io/docs/specs/otel/metrics/data-model/)
- Prometheus trata quebras de monotonicidade e extrapola taxas e incrementos em janelas. Uma série legada sem contrato pode admitir outras leituras para a mesma queda. [Documentação das funções](https://github.com/prometheus/prometheus/blob/main/docs/querying/functions.md)
- A síntese a partir de exemplos em FlashFill mostra o valor e a ambiguidade de exemplos parciais. Aqui os manuais propõem hipóteses e as testemunhas podem eliminá-las. [Gulwani, POPL 2011](https://www.microsoft.com/en-us/research/publication/automating-string-processing-spreadsheets-using-input-output-examples/)
- Iceberg usa snapshots e troca atômica de metadados para visibilidade consistente. Empregamos transações SQLite e comparação de geração no catálogo local. [Especificação](https://iceberg.apache.org/spec/)
- PROV-DM separa entidades, atividades e derivação. Guardamos insumos, receitas, traços e versão do catálogo em uma linhagem concreta. [W3C](https://www.w3.org/TR/prov-dm/)

Hipótese a falsificar: entre duas interpretações propostas que respeitam as testemunhas disponíveis, nenhuma publicação deve esconder uma divergência sobre um intervalo do lote. Uma publicação nessas condições refuta a implementação. Um experimento separado testa o limite semântico: duas interpretações igualmente erradas podem concordar em todos os pontos. A hipótese é condicional ao conjunto de hipóteses e às testemunhas. Não reivindicamos primazia.
