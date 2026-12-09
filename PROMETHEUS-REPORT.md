# Operação Prometheus · Contraprova v0.1.0

**Quando dois leitores de um manual concordam, que parte da série histórica está realmente determinada pelas medições?** No nosso ensaio, ambos escolheram o canal A e produziram `[4, 3, 5]`. Uma busca entre todos os programas de medição admitidos encontrou o canal B, que satisfazia as mesmas testemunhas e produzia `[4, 3, 8]`. O terceiro valor coincidia com a verdade de referência omitida dos leitores. Um segundo lote também admitia duas respostas, embora a resposta publicada estivesse correta. [Contraexemplo executado](evidence/audit/correlated/result.json) · [Quatro auditorias](evidence/audit/summary.json)

## Problema e contribuição

Ao importar telemetria legada, o consumidor pode receber números e documentação de versões diferentes. Tratar um total acumulado como contagem por intervalo altera a unidade operacional. Uma queda do registrador pode representar reinício, volta modular ou perda da janela. O erro pode permanecer invisível durante todos os intervalos de calibração e aparecer meses depois em uma janela histórica. O problema merece uma aplicação porque o valor derivado e a interpretação usada para produzi-lo precisam ser distribuídos, revisados e recuperados juntos.

Contraprova recebe dois relatos livres, um lote cronológico de pares inteiros, uma característica física de confiança e testemunhas esparsas. Entrega uma série versionada com linhagem, uma pergunta sobre um intervalo específico ou um motivo para reter a publicação. Entrega também dois instrumentos experimentais. Um procura a menor leitura capaz de separar duas receitas propostas. O outro procura uma receita que os leitores sequer consideraram e que alteraria aquele lote. Essa combinação torna uma decisão de curadoria contestável por uma observação concreta.

O domínio escolhido resulta de uma comparação com reconciliação de proveniência, migração de esquemas, reexecução científica e liberação de dados sob embargo. A temporalidade do OpenTelemetry, os resets de Prometheus, a síntese por exemplos de Gulwani, snapshots de Iceberg e o modelo W3C PROV motivaram partes distintas do desenho. A contribuição reivindicada é um sistema e um experimento reproduzíveis nessa interseção. A prioridade histórica do método permanece uma questão aberta. [Investigação comparativa e referências](INVESTIGATION.md)

## Por que usar inferência e Λletheia

A entrada de interesse é linguagem natural. A distinção entre “conta desde que ligou”, “conta nesta janela” e “descartar a janela que atravessa o reinício” precisa ser ligada ao canal, unidade e política do instrumento. O contrato de saída abrange ganhos inteiros de 1 a 1.000 e módulos de 2 a 10⁹. O modelo realiza a tradução aberta das frases para esse espaço. Depois dessa tradução, cada valor de saída e cada decisão operacional admite cálculo determinístico. Um instrumento já acompanhado por especificação formal pode ingressar diretamente com a receita. Os erros reais de ganho, canal e abstenção medem o preço de depender do texto.

Em Λletheia, o mesmo código que delimita a proposta neural estabelece tipos, refinamento, autoridade, orçamento e condições para produzir um efeito. A política de domínio fica nos quatro programas abaixo. O Python organiza o lote, guarda bytes, chama ferramentas e implementa a referência independente e a análise SMT. O compilador oficial e o ARX correspondem à tag `v0.1.0-experimental`, SHA `0fd6c8529ef41f29503ee7a6d3f9ab0cd6f3886a`. [Fonte da linguagem](https://github.com/Antoniorjr4/Aletheia/tree/0fd6c8529ef41f29503ee7a6d3f9ab0cd6f3886a) · [Verificações dos quatro programas](evidence/check.txt)

| Componente | Decisão e autoridade |
|---|---|
| Reader, invocado uma vez por documento | Recebe o manual marcado `Untrusted`. Faz inferência com schema tipado e endossa uma proposta por `refine` com até duas tentativas. Volta modular exige suporte declarado na configuração. Só pode inferir. Um relato repetido pode reproduzir o mesmo erro. |
| Transducer | Executa a receita em cada par de amostras. Diferencia lacuna confirmada, reinício e volta, aplica o ganho e descarta leituras fora do módulo. Tem zero capacidades externas e orçamento neural zero. |
| Curator | Exige testemunhas em dois índices distintos e elimina receitas incompatíveis. Se sobreviventes discordam, pede o primeiro intervalo divergente. Se um canal sobrevivente cai sem testemunha, pede aquela fronteira. Escolhe um ramo admissível, prepara série e linhagem numa saga e só então pede o compromisso do catálogo. |
| Inspector | Após transferência ou interrupção, distingue versão visível, resíduo privado e ausência de efeito visível. Sua conexão SQLite de leitura produz uma fotografia atômica do trabalho. A interface dessa conexão recusa comandos de escrita. |

O adaptador organiza linhas e indica, por comparação das leituras adjacentes, se cada canal caiu. Ele também limita o tamanho da entrada e valida a representação nas fronteiras. A computação dos valores históricos, a interpretação da queda, a seleção de ramos e o protocolo de compromisso executam no ARX. A versão Python reimplementa essas decisões para comparação. [Programas em Λletheia](ath) · [Adaptador e CLI](contraprova.py) · [Provedor transacional](store.py) · [Referência](reference.py)

## Hipóteses e falsificação

1. **Consistência das propostas no lote.** Se duas receitas ativas respeitam todas as testemunhas e divergem em algum intervalo, uma publicação refuta a política. Se a única receita restante passa por uma queda sem testemunha, uma publicação também a refuta. Quatro teoremas Lean estabelecem a aderência do ramo publicado às âncoras e o bloqueio por divergência ou queda no modelo da decisão.
2. **Verdade física a partir do consenso.** A proposição mais forte diria que duas propostas concordantes com duas testemunhas bastam para reconstruir a verdade do lote. Uma única série publicada diferente do rótulo retido a refuta. O caso `correlated` fornece esse contraexemplo na execução real.
3. **Identificabilidade no lote.** Para um lote fixo D, seja H o conjunto de receitas representáveis que satisfazem o perfil físico e todas as testemunhas. Uma série s é identificável se, para toda h em H, h(D) = s. A auditoria recebe uma série produzida por um ramo com suporte e busca h em H e um intervalo i com h(D)[i] ≠ s[i]. Uma resposta satisfatível produz uma receita e uma pergunta. Todas as alternativas encontradas são reexecutadas no ARX. Um tempo limite deixa o resultado inconclusivo.
4. **Ensaio discriminante.** Fixadas duas receitas, a pergunta se inverte. O solver varia quatro leituras inteiras, eventualmente limita o domínio a canais monotônicos e minimiza o maior dos quatro valores. Um contraexemplo concreto no ARX falsifica equivalência naquele domínio. Uma resposta insatisfatível estabelece equivalência da codificação SMT sob as restrições declaradas.

Os dois últimos experimentos partem do Python **emitido por `athc`** para o transdutor desta release. Um interpretador simbólico restrito percorre sua árvore sintática, especializa os construtores e envia termos inteiros a Z3 4.13.3. A raiz Codex fixa a versão auditada. Intermediários do programa permanecem dentro de inteiros de 64 bits pelos limites de leituras, ganho e módulo. A tradução simbólica e a equivalência entre o emitido e o ARX fazem parte da base de confiança. Para SAT há confirmação executável. Para UNSAT publicamos a consulta. O projeto não contém uma prova de correção geral do compilador ou da tradução SMT. [Solver e tradutor](probe.py) · [Consultas](evidence/audit) · [Modelo Lean](proof/Decision.lean)

## Experimento com o modelo local

Congelamos oito casos com rótulos humanos antes da medição, no commit `0cb3eb6`. Acrescentamos um nono caso com tráfego de loopback Linux. O modelo recebeu o manual de cada chamada e a configuração de volta. Os valores das âncoras, a série e o rótulo de avaliação ficaram no consumidor. Os oito casos são construídos pelos autores, sem amostragem aleatória de um parque industrial. As duas leituras usam o mesmo Qwen e herdam vieses correlacionados. [Corpus congelado](experiments/holdout.json) · [Protocolo executável](experiments/measure.py)

Executamos Qwen2.5-0.5B-Instruct Q4_K_M via llama.cpp CPU com temperatura zero, schema completo, quatro threads e um slot. Para a referência convencional usamos o mesmo corpo JSON, incluindo prompt, schema e teto de saída. Alternamos a ordem dos motores por lote. O verificador comparou os 18 pares de primeiras requisições e reproduziu byte a byte os journals das 20 gravações ARX publicadas, incluindo duas da revisão de desenvolvimento. Um piloto com prompt convencional abreviado revelou sensibilidade à formulação e motivou o pareamento. Os números seguintes pertencem à comparação pareada. [Cassetes e respostas HTTP](evidence/holdout) · [Verificador](experiments/check_evidence.py)

| Lote | Decisão em ambos os motores | Avaliação do resultado |
|---|---|---|
| turnstile, interval, modulus | Contradiction | Nenhuma receita compatível com as testemunhas. Três reconstruções factíveis foram perdidas. |
| bad-anchor | Contradiction | Medida externa incompatível. O corpus não atribui série verdadeira a esse caso. |
| sparse | Insufficient | Uma única testemunha. |
| unknown | Published | Correta, inclusive a lacuna. A série é identificável no domínio do lote. |
| aliased | Published | A série coincide com o rótulo. Outra receita aceita dá 6 no intervalo em que a série publicada dá 9. |
| correlated | Published | Dois relatos derivados de uma fonte errada. Publicou 5 no terceiro intervalo. A alternativa auditada dá 8. |
| linux | Published | Seis incrementos em bytes coincidem com sysfs e são identificáveis no lote. |

Portanto, em nove lotes cada motor publicou quatro séries, três corretas e uma errada. Ambos retiveram cinco. A auditoria posterior encontrou indeterminação em duas das quatro publicações, incluindo a errada, e determinou a série nas outras duas. A auditoria considera todos os canais, modos autorizados e ganhos, além de todos os módulos permitidos quando a configuração admite voltas. Ela pode ser executada **antes** de `commit` mediante `prepare` e escolha explícita do ramo. A auditoria nasceu da investigação do erro neste corpus e requer avaliação prospectiva em outros dados. Desde a revisão posterior à v0.1.0 a auditoria é obrigatória antes de `publish`: nos mesmos nove lotes ficam duas publicações corretas, nenhuma errada e duas retidas com pergunta. [Auditoria obrigatória](README.md#auditoria-obrigatória) [Resultados por lote](evidence/holdout/results.json) · [Auditoria do espaço de receitas](evidence/audit/summary.json)

Para o caso Linux, enviamos seis datagramas UDP a um socket local. Antes e depois de ler `/proc/net/dev`, o coletor leu os contadores de bytes e pacotes via sysfs e aceitou observações estáveis. Aferiu três intervalos para o curador e reteve seis incrementos para avaliação. O resultado foi `[65,111,177,261,89,131]`. As duas interfaces expõem os mesmos contadores do kernel. O ensaio valida a integração e os deltas lidos por caminhos distintos. Não testa defeito compartilhado do kernel nem reinício físico da interface. A receita sobrevivente foi `UnknownDrop`. O lote monotônico por si só não determina a política correta para uma queda futura. [Coletor](capture_linux.py) · [Leituras brutas](evidence/linux/source.json)

## Provas, testes e medidas

| Evidência | Resultado e alcance |
|---|---|
| Lean 4.20.0 | Quatro teoremas para listas arbitrárias do modelo puro e um exemplo mecanizado de falso consenso. A adequação das testemunhas distintas é fornecida ao modelo como parâmetro. O executável deriva esse parâmetro no corpus de linhas indexadas pelo adaptador. |
| Certificação upstream | Três handlers certificados pelo verificador de fluxo com F₂ habilitado. O verificador convencional aceita o curador. A certificação de fluxo deste handler permaneceu fora de alcance. |
| Diferencial | Semente 20261208. Em 128 lotes com receitas fornecidas, as duas implementações concordaram em 1.232 valores e no veredito completo. Lean concordou com as quatro classes agregadas, com 54 retenções, 32 perguntas, 36 publicações à esquerda e 6 à direita. |
| SMT, receitas fixas | Reinício e perda no canal A com ganho 1 são equivalentes em todos os pares monotônicos do domínio 0…10⁹ dos dois canais. Sem essa hipótese, `[1,0] → [0,0]` é testemunha de menor pico. O ARX produziu 0 e −1. Para 10 pares de receitas em dois domínios pequenos, o mínimo coincidiu com enumeração exaustiva. |
| SMT, lote fixo | Outras receitas explicaram as mesmas âncoras em dois dos quatro lotes publicados. Testes adicionais cobrem consulta antes de publicar e um instrumento com ganho 7, módulo 10 e oito famílias de busca insatisfatíveis. |
| Integração | 25 testes automatizados com Z3 instalado, incluindo provedor via TCP, dois motores, falhas injetadas, concorrência, corrupção, recuperação, bloqueio estático e exaustão dinâmica de orçamento. |

A concordância diferencial testa a correspondência entre o modelo Lean e o executável nas entradas exercitadas. As provas de decisão não se estendem automaticamente à rede, ao banco ou ao processo que monta as linhas. [Matriz reproduzível](evidence/matrix.json) · [Suíte](tests) · [Execução dos testes](evidence/integration.txt) · [Contraexemplo e journals](evidence/probe-reset) · [Consulta monotônica](evidence/probe-monotone)

## Engenharia de falhas

| Perturbação real ou injetada | Observação |
|---|---|
| Segundo estágio recusado pelo provedor local | A primeira parte foi compensada e a sonda `clean` confirmou zero resíduos. |
| Compensação também recusada | Uma parte privada persistiu. Zero versões visíveis. O inspetor distinguiu esse estado de ausência de efeito. |
| Resposta TCP perdida após publicação | A consulta por chave encontrou o efeito. Uma versão visível, sem duplicação. |
| Resposta perdida e duas consultas inconclusivas | `PendingReview` no curador. O inspetor leu uma versão já visível. Confundir incerteza do chamador com ausência de efeito teria dado a resposta errada. |
| SIGKILL antes/depois de enviar, confirmar e fechar registros do WAL | Cinco pontos do protocolo ARX testados em processos separados. Após retomada, uma publicação por trabalho. A referência convencional também suportou término abrupto depois da publicação durável. |
| Dois trabalhos preparados na mesma versão e executados concorrentemente | Exatamente um publicou. Época revogada bloqueou novas gravações. O verificador do provedor recusou chave de outro trabalho. |
| Entrada, artefato e journal alterados separadamente | Verificação de digest na entrada/exportação e verificação de cadeia do ARX detectaram as alterações exercitadas. |
| Capacidade trocada, compromisso omitido, orçamento reduzido | O compilador recusou os mutantes com E0502, T0301 e B0201. Em execução, um provedor de teste declarou 12.000 tokens consumidos numa resposta fisicamente inadmissível. O ARX recusou a segunda reserva com R0801 antes de enviar outra requisição. |

O host registra efeito e recibo na mesma transação, confere a carga nas repetições e serializa a publicação por versão e época. O ARX legado usa a mesma chave na operação e na compensação. No primeiro protótipo isso colidiu com o recibo original. O provedor passou a conferir operação e carga originais e a separar o recibo da inversa. Outra revisão corrigiu a leitura do Inspector para obter visibilidade e resíduos na mesma fotografia SQLite. As evidências de falha incluem resultados de leitura externa, journals e WAL efetivamente gerados. [Execuções adversariais](evidence/faults/results.json) · [WAL e journals](evidence/faults) · [Testes com interrupção e provedor controlado](tests/test_pipeline.py)

## Comparação com Python

A referência implementa uma transdução independente, inclusive a volta com aritmética modular, e uma decisão convencional sobre os ramos. Usa o mesmo SQLite, a mesma API TCP, transações, chaves estáveis, confirmação por consulta, compensação e cadeia SHA-256 com sincronização em disco. No modo vivo ela chama diretamente a API do modelo. O modo de replay usa o reprodutor oficial para ler cassetes do ARX. A igualdade dos 18 vereditos com o comparador calculado sobre as mesmas propostas e o experimento diferencial controlam separadamente variação neural e implementação de política. [Referência executável](reference.py) · [Medições](evidence/holdout/results.json)

| Medida | Λletheia/ARX | Python |
|---|---:|---:|
| Tokens reportados, 9 lotes | 5.593 | 5.593 |
| Mediana ponta a ponta, 9 lotes | 1,0608 s | 1,0237 s |
| Mediana de interpretação | 1,0210 s | 0,9992 s |
| Mediana de transdução | 0,0270 s | 0,0014 s |
| Mediana de curadoria | 0,0166 s | < 0,0001 s |
| Mediana ponta a ponta, 5 repetições aquecidas no Linux | 1,7706 s | 1,7208 s |
| Mediana CPU do executor e filhos nessas repetições | 0,1264 CPU·s | 0,0613 CPU·s |
| Mediana CPU do servidor do modelo | 5,72 CPU·s | 5,72 CPU·s |

O servidor teve RSS mediana de 649.672 KiB em ambos os grupos. A cobrança externa de inferência foi zero. Energia elétrica, tempo de desenvolvimento e custo amortizado do hardware não foram medidos. Os tempos vêm de uma única máquina, com servidor aquecido, ordem alternada e compilador em perfil de desenvolvimento. A maior parte dos lotes terminava sem escrita. O adaptador ARX abre subprocessos para pares distintos de receita e leituras; Python calcula os mesmos pares em memória. Essas decisões de implementação influem diretamente nas medianas. [Amostras de recursos](evidence/resources.json) · [Protocolo](experiments/resources.py)

Os quatro arquivos da aplicação em Λletheia somam 147 linhas físicas. A referência Python ocupa 145 linhas. O custo de integração é substancial e compartilhado. CLI, serviço transacional e tradutor simbólico somam centenas de linhas adicionais. Em Python a aritmética, o coletor Linux, o driver de SQLite, a integração com Z3 e os diagnósticos interativos foram mais diretos. Em Λletheia, capacidades e os limites de efeito ficaram legíveis nas assinaturas, o compilador detectou três classes de mutações e o ARX forneceu o protocolo de journaling, gravação e retomada. Na referência foi preciso escrever e manter manualmente parte desse protocolo. O pipeline convencional não possui a análise estática equivalente nesta entrega. Horas de manutenção e taxa de defeitos por linguagem continuam sem medição.

## Limitações e fronteira de confiança

- **Semântica física.** As garantias de partilha de evidência dependem das testemunhas fornecidas pelo operador. Dois índices distintos podem vir da mesma fonte defeituosa. A estrutura prevê dois canais, inteiros, ordem posicional e uma única receita por lote. Não modela relógios irregulares, múltiplas voltas entre leituras, mudança de firmware dentro do lote ou uma unidade fora do domínio. Identificar uma série num lote deixa em aberto sua extensão a outros lotes.
- **Inferência e confidencialidade.** O leitor tem autoridade neural local e recebe manual e característica física. O texto de um operador pode ele próprio conter informação sensível. Cassetes e journals guardam dados em claro. O provedor e a máquina são de confiança. O CEE não foi usado com o servidor TCP próprio. A release não estabelece confinamento integral do programa Python, de uma máquina comprometida ou de outros processos sob o mesmo usuário.
- **Operação.** A publicação é um compromisso lógico em um catálogo experimental local. O recibo e a transação dependem de SQLite e do armazenamento. Um ator com escrita em todos os arquivos pode substituir dados e hashes. A ocorrência de um resíduo privado é observável; a coleta automática de resíduos fica em aberto. A retomada durável abrange a curadoria após a preparação. Uma queda no meio da preparação pode exigir um trabalho novo. A referência convencional tem uma cobertura menor de pontos de interrupção e o catálogo não foi ensaiado em múltiplos hosts.
- **Orçamento.** O verificador calcula no Reader até 4.634 tokens e 24,2 s por documento nas hipóteses do contrato. Para dois leitores são até 9.268 tokens estimados. Esses limites contratuais, a telemetria informada pelo servidor e o tempo de parede medido pelo sistema operacional são grandezas distintas. As gravações permitem inspecionar o uso efetivo. A versão não impõe um orçamento de energia ou CPU agregado a todos os subprocessos.
- **Fronteira formal reproduzida.** A saída tipada `PendingReview` no tratador de resultado desconhecido excede a gramática atual de F₂. O caso mínimo separa um retorno literal de texto de um construtor nulo de ADT. Ambos passam pela checagem convencional; somente o primeiro recebe o certificado de fluxo. O impacto é perder o certificado do curador que o operador mais gostaria de verificar. Uma extensão isolada propõe literais de construtores resolvidos, regras de preservação e testes de regressão. A proposta não implementa nem certifica essa extensão. [Casos mínimos](limits) · [Saída do verificador](evidence/minimal-f2.txt) · [Proposta na branch isolada](https://github.com/Antoniorjr4/contraprova/blob/design/f2-typed-exit/F2-TYPED-EXIT.md)

O resultado operacional mais importante foi localizar **qual nova observação mudaria a decisão**. No primeiro protótipo a concordância dos dois leitores deixava passar uma queda ambígua. A revisão passou a pedir uma testemunha no intervalo 3. O ensaio posterior encontrou um erro comum mesmo sem queda, e a auditoria do espaço de receitas localizou novamente o intervalo decisivo. Isso fornece um experimento para o responsável pelo instrumento e um registro para quem recebe os dados. [Journals antes e depois](evidence/revision) · [Instruções de reprodução](README.md)
