# Contraprova

**Reconstrução auditável de telemetria em Λletheia.** Um contador passou de 110 para 4. O manual de operação manda contar quatro eventos após o reinício. A nota de manutenção diz que a queda invalida todo o intervalo. As duas interpretações explicam perfeitamente as medições anteriores. Qual valor entra na série histórica?

Contraprova lê as duas fontes com um modelo local, compila as interpretações em receitas tipadas, executa ambas e aponta a medição que resolveria o impasse. Uma testemunha nova gera uma revisão com linhagem própria. Antes de qualquer publicação, uma auditoria obrigatória busca uma terceira interpretação que a evidência também permitiria. Se ela existir, a série fica retida e a resposta indica onde medir. Em um dos ensaios, ela encontrou precisamente o erro que os dois leitores haviam aceitado. [Relatório técnico](PROMETHEUS-REPORT.md) · [Resultado do caso](evidence/audit/correlated/result.json)

## Executar a release

O caminho básico usa Linux, Git, Python 3.10+ com SQLite e a CLI oficial da Λletheia. O workspace da linguagem declara Rust 1.87 ou posterior. Execute na raiz do clone do Contraprova. O compilador fica em uma pasta irmã.

```sh
git clone --branch v0.1.0 https://github.com/Antoniorjr4/contraprova.git
cd contraprova
git clone --depth 1 --branch v0.1.0-experimental https://github.com/Antoniorjr4/Aletheia.git ../aletheia-v010
git -C ../aletheia-v010 rev-parse HEAD
cargo build --locked --manifest-path ../aletheia-v010/Cargo.toml -p athc
export ATHC="$(cd ../aletheia-v010 && pwd)/target/debug/athc"
```

O SHA da dependência é `0fd6c8529ef41f29503ee7a6d3f9ab0cd6f3886a`. Para reproduzir as inferências gravadas e reconstruir os seis intervalos do Linux, bastam o compilador e Z3 (`requirements-probe.txt`, ver abaixo), porque nenhuma série é publicada sem a auditoria. Sem Z3 o veredito é `Unaudited` e nada entra no catálogo. O ARX reexecuta os leitores a partir das respostas gravadas e calcula novamente a série. O catálogo e a linhagem são criados na sua máquina.

```sh
estado=$(mktemp -d)
python3 contraprova.py --state "$estado" run evidence/linux/input.json --replay evidence/holdout/linux/ath
python3 contraprova.py --state "$estado" export
```

Resultado em bytes por intervalo: `[65, 111, 177, 261, 89, 131]`. O diretório em `--state` conserva as entradas, journals, arquivo de recuperação e catálogo. Cada comando que publica uma série imprime a versão correspondente. [Captura bruta em procfs e sysfs](evidence/linux/source.json)

## Resolver uma divergência

Este exemplo usa duas receitas explícitas para tornar o conflito reproduzível. A entrada tem duas testemunhas, cada uma com dez eventos. No terceiro intervalo as hipóteses predizem `4` e `-1`. O JSON de saída identifica a pergunta e as duas amostras. Neste ensaio a testemunha adicional declara que o intervalo foi perdido.

```sh
estado=$(mktemp -d)
python3 contraprova.py --state "$estado" run examples/disagreement.json \
  --script examples/challengers.json > "$estado/pergunta.json"
job=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["job"])' "$estado/pergunta.json")
cat "$estado/pergunta.json"
python3 contraprova.py --state "$estado" witness "$job" 3 -1
python3 contraprova.py --state "$estado" export
```

A série revisada é `[10, 10, -1, 11]`. O artefato identifica a receita, o trabalho anterior, seu hash e as testemunhas utilizadas.

## Fornecer manuais e observações novos

`manuals` contém dois relatos livres de até 1.600 bytes UTF-8 cada. `samples` contém de 2 a 129 pares cronológicos `[A,B]`. Os valores são inteiros de 0 a 10⁹. A primeira leitura estabelece a linha de base. A chave `"1"` em `anchors` corresponde à passagem da primeira leitura para a segunda. Uma chave ausente significa que o intervalo não foi aferido. O valor `-1` significa que uma testemunha confirmou a lacuna. `allow_wrap` vem da configuração física do instrumento. [Exemplo completo](examples/disagreement.json)

Para executar inferência nova, use o servidor compatível com a API de chat do llama.cpp em loopback. A medição publicada usou a distribuição CPU `b13056`, quatro threads, um slot e Qwen2.5-0.5B-Instruct Q4_K_M. Baixe o arquivo público `qwen2.5-0.5b-instruct-q4_k_m.gguf` e verifique o SHA-256 `74a4da8c9fdbcd15bd1f6d01d621410d31c6fc00986f5eb687824e7b93d7a9db`. [Pesos e revisão](https://huggingface.co/Qwen/Qwen2.5-0.5B-Instruct-GGUF/tree/9217f5db79a29953eb74d5343926648285ec7e67) · [llama.cpp b13056](https://github.com/ggml-org/llama.cpp/releases/tag/b13056)

```sh
llama-server --model qwen2.5-0.5b-instruct-q4_k_m.gguf \
  --alias contraprova/local --host 127.0.0.1 --port 18381 \
  --device none --threads 4 --parallel 1 --ctx-size 4096 --no-webui
```

Em outro terminal, com `ATHC` definido, rode sua entrada ou faça uma captura nova. O coletor envia seis datagramas ao próprio computador e lê os contadores locais. A captura precede a inferência para evitar contar tráfego do modelo no experimento.

```sh
area=$(mktemp -d)
python3 capture_linux.py "$area/captura"
python3 contraprova.py --state "$area/catalogo" run "$area/captura/input.json" --local-port 18381
python3 contraprova.py --state "$area/catalogo" export
```

Uma execução viva pode recusar uma receita ou pedir uma medição. `--engine python` seleciona a implementação convencional. As respostas originais ficam em cassetes ARX ou em registros HTTP do cliente Python. No modo `--script` quem fornece a proposta é o operador. No modo `--replay` é obrigatório que manual e configuração correspondam à gravação.

## Interrogar o modelo de medição

Instale a dependência num ambiente virtual. Ela é exigida para publicar. Os dois comandos escrevem consultas SMT-LIB inspecionáveis em diretórios novos.

```sh
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -r requirements-probe.txt
python contraprova.py --state "$estado" probe "$job" --out "$estado/ensaio"
python contraprova.py --state "$estado" probe "$job" --monotone --out "$estado/ensaio-monotono"
python experiments/audit_published.py "$estado/auditoria-dos-nove-lotes"
```

- **`probe` fixa duas receitas e varia as leituras.** Ele procura um ensaio de menor amplitude que produza saídas diferentes. Para reinício e perda, o menor ensaio é a queda de 1 para 0. Com monotonicidade nos dois canais, essas receitas são equivalentes em todo o domínio especificado. `--against receita.json` troca o segundo programa para uma análise hipotética.
- **`audit` fixa o lote e varia a receita.** Ele considera canais, ganhos, modos e, quando habilitados, módulos inteiros em todo o intervalo permitido. Retorna uma alternativa que respeita todas as testemunhas e muda a série, equivalência observacional no lote ou resultado inconclusivo. Cada alternativa encontrada é conferida no ARX. `commit` e `run` executam esta auditoria sozinhos antes da curadoria. O comando avulso continua disponível: `audit JOB --out DIRETORIO` num trabalho publicado ou `audit JOB --branch 0 --out DIRETORIO` após `prepare`.

## Auditoria obrigatória

O host roda a auditoria em cada ramo que respeita as testemunhas e grava o veredito em `audit.json`, ligado ao hash da entrada. O veredito chega ao programa `ath/curate.ath` por dois caminhos:

- a ferramenta `audit_verdict(c: Cap[Audit], branch)` responde `0` (identificado), `k > 0` (outra receita compatível muda o intervalo `k`) ou `-1` (inconclusivo ou sem Z3). O curador devolve `Unidentified { idx }` ou `Unaudited` sem tocar no catálogo;
- o efeito irrevogável `publish` traz o contrato `requires s.member("identified", branch)`. O ARX confere esse contrato na fronteira do efeito, sobre a fotografia confiável que o host escreve só com os ramos liberados. Mesmo um curador alterado que pulasse a pergunta recebe `R0630` antes de qualquer escrita. O serviço SQLite repete a checagem para os dois motores.

Com `Unidentified`, o JSON traz `question` com o intervalo, as duas previsões, as duas receitas e o par de amostras. `witness JOB INTERVALO VALOR` registra a medição e reexecuta tudo, inclusive a auditoria.

| Corpus | Sem auditoria (v0.1.0) | Com auditoria obrigatória |
|---|---|---|
| 9 lotes Qwen gravados | 4 publicadas, 1 errada (`correlated`) | 2 publicadas, 0 erradas, 2 retidas (`correlated`, `aliased`) |
| 128 lotes do diferencial | 42 publicadas, 0 erradas | 37 publicadas, 0 erradas, 5 retidas |

O preço é reter séries corretas quando o lote não as determina: `aliased` estava certa. Com a testemunha pedida (intervalo 3, valor 9) ela é publicada. Em `correlated` a testemunha verdadeira (8) leva a `Contradiction`, porque nenhum dos dois leitores propôs a receita do canal B. Nada errado é publicado, mas a série certa ainda depende de uma nova proposta. [Resultados](evidence/audit-gate/summary.json)

**Limite registrado para a linguagem.** Hoje a garantia é um monitor em tempo de execução: o contrato `requires` sobre uma fotografia que o host escreve sem assinatura, mais o desvio explícito no curador. O `athc check` não prova que `publish` é inalcançável sem o veredito. Para isso a Λletheia precisaria de um destes recursos, que não existem na v0.1.0-experimental: uma ferramenta que devolva uma capacidade ou testemunha linear não forjável (por exemplo `audit(...) -> Cap[Catalog]` consumida por `publish`), ou a descarga estática da obrigação `requires` a partir do resultado de uma ferramenta. Assinar a fotografia com uma `authority` já é possível e fica como passo seguinte.

## Operar o catálogo

| Comando | Efeito |
|---|---|
| `prepare ARQUIVO` | Processa as interpretações e fixa insumos, geração e revisão em um trabalho durável. Aceita as mesmas opções de inferência que `run`. |
| `commit JOB` | Executa a curadoria em Λletheia. Uma série aceita e sua linhagem tornam-se visíveis na mesma transação SQLite. |
| `resume JOB` | Retoma uma curadoria interrompida com o WAL do trabalho. |
| `inspect JOB` | Consulta, com autoridade de leitura, uma fotografia consistente das versões e resíduos do trabalho. Útil após `PendingReview`. |
| `status` e `export --version N` | Consultam versão/época e exportam uma versão específica com verificação do digest. |
| `revoke` | Avança a época **do catálogo local selecionado**. Trabalhos preparados na época anterior perdem autoridade para criar versões. |

## Reproduzir a validação

Use o ambiente virtual acima para incluir Z3. Para a verificação formal, use Lean 4.20.0. `ath-flow` é o verificador de fluxo da própria release.

```sh
(cd ../aletheia-v010/lean && lake build ath-flow)
export ATH_FLOW="$(cd ../aletheia-v010/lean && pwd)/.lake/build/bin/ath-flow"
export ATH_FLOW_F2=1
for f in ath/*.ath; do "$ATHC" check "$f" || exit 1; done
python -m unittest discover -s tests -v
python experiments/check_evidence.py
dir=$(mktemp -d)
python experiments/differential.py "$dir/matrix.json"
cmp evidence/matrix.json "$dir/matrix.json"
lean -DwarningAsError=true --run proof/Decision.lean "$dir/matrix.json"
python experiments/faults.py "$dir/falhas"
python experiments/audit_published.py "$dir/auditoria"
```

Com o servidor local ativo, `python experiments/measure.py --out "$dir/medicao"` repete o estudo de inferência. `python experiments/resources.py --pid PID_DO_LLAMA --out "$dir/recursos.json"` mede CPU e memória no Linux. Os resultados publicados incluem a comparação entre motores, as consultas SMT, o contraexemplo semântico e o limite de certificação do curador. [Evidências](evidence) · [Investigação e cinco propostas](INVESTIGATION.md) · [Licença Apache-2.0](LICENSE)
