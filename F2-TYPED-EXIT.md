# F₂ · Saída tipada de uma reconciliação esgotada

**Proposta de extensão para avaliação.** O curador do Contraprova usa o mesmo tipo algébrico para todos os resultados. Quando a consulta por chave continua inconclusiva, transfere a obrigação linear e devolve `PendingReview`. A CLI aceita o programa e o ARX executa o tratador. O certificado de fluxo fica indisponível. A aplicação precisa distinguir esse caso de uma recusa e de uma reversão confirmada. [Reprodução executada](evidence/minimal-f2.txt) · [Efeito visível com resultado desconhecido](evidence/faults/inconclusive)

## Ponto exato da restrição

Na revisão `0fd6c8529ef41f29503ee7a6d3f9ab0cd6f3886a`, a função Rust `handler_f2` verifica a forma da cláusula e a identidade da variável linear. Depois da transferência ela aceita texto, inteiro, booleano ou ausência de expressão final, representada por unidade. O diagnóstico exemplifica a variante textual. Um construtor nulo como `Review` falha nesse último teste. [Implementação de referência](https://github.com/Antoniorjr4/Aletheia/blob/0fd6c8529ef41f29503ee7a6d3f9ab0cd6f3886a/crates/ath-check/src/flow.rs#L256)

```sh
export ATH_FLOW_F2=1
"$ATHC" check limits/textual.ath
"$ATHC" check limits/typed.ath
```

Com o verificador Lean instalado, o primeiro programa é certificado. O segundo passa a checagem convencional e recebe o diagnóstico de forma fora do fragmento. Ambos realizam um único commit queryable com a mesma estratégia de reconciliação.

## Mudança proposta

Permitir como expressão final exatamente um construtor fechado sem campos de um ADT nominalmente resolvido. O contexto deve identificar a declaração do tipo retornado pelo tratador e o construtor de maneira unívoca. A extensão acrescentaria à representação de literais do fragmento um caso com **identidade do tipo e identidade do construtor**, ambas obtidas do resolvedor. A serialização empregaria o formato canônico de declaração da linguagem. Operandos abertos, projeções, campos computados, chamadas e construtores com carga permaneceriam fora desta extensão.

No formalismo de fluxo, o literal teria o mesmo valor em execuções relacionadas do mesmo programa. Avaliá-lo teria traço vazio e conservaria o estado de capacidades. A transferência continuaria a consumir a identidade pendente antes da produção do valor. A interface Rust–Lean precisaria de uma versão de esquema inequívoca. Um verificador que desconhecesse o novo caso recusaria aquele certificado.

## Obrigações para implementação

1. Provar resolução única e preservação do tipo do novo literal ao traduzi-lo da superfície. Testar construtores de mesmo nome em tipos distintos e descartar anotações que produzam ambiguidade.
2. Estender decodificação e semântica de valores no modelo Lean. Provar igualdade relacional, pureza e ausência de estado pendente adicional para a nova regra.
3. Reexecutar a prova de fluxo do tratador esgotado e as verificações diferenciais com ARX. Cobrir resultado resolvido, combustível esgotado e transferência exata da mesma obrigação. Comparar valores **e** traços.
4. Verificar compatibilidade dos literais existentes e preservar o comportamento de fragmentos anteriores com F₂ desabilitado. A admissão deve falhar fechada quando a tradução do valor exceder o subconjunto.
5. Adicionar o par mínimo como teste positivo/controle e negativos para construtor com campo, construtor de outro tipo, transferência duplicada, saída dependente de entrada confidencial e retorno efetuado antes da transferência.

**Critério restrito de sucesso.** O caso mínimo tipado obteria o certificado sob as mesmas hipóteses operacionais já exigidas para o literal textual. Depois seria necessário tentar o curador integral e registrar separadamente as demais construções recusadas. Esta branch contém a proposta e os casos mínimos da aplicação. Sua validação formal e implementação no verificador são trabalho futuro.
