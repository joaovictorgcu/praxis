# Perguntas prováveis — e a resposta curta

Para cada pergunta: a resposta em poucas frases, onde está no código e qual slide abre.
O último slide do deck ("Perguntas: onde está cada resposta") tem um botão para cada uma.

## 1. Onde a peça é gerada e onde ela fica guardada?

O texto é gerado **em memória**: `GeradorDocumento.gerar(DadosDocumento)` devolve uma `String`,
dentro da transação de `GerarDocumentoService.executar`. Ele é gravado no banco em dois
lugares: `documento.conteudo` (texto atual) e `documento_versao.conteudo` (o texto inteiro de
cada versão). **Não existe arquivo em disco.** O nome do arquivo
(`peticao_inicial-<CNJ>.txt`) só é montado na hora do download, por
`DocumentoGerado.nomeArquivo()`. O formato é texto puro; PDF e DOCX estão no Release 2 do mapa
de histórias e não foram implementados.

Slide: "A peça em quatro momentos".

## 2. De onde vem cada dado que aparece na peça?

- número do processo, cliente e comarca: do `Processo`, lido por `ProcessoRepositorio.porNumero`;
- quem assina: `Processo.getResponsavel()`;
- fatos, fundamentos, valor da causa etc.: do formulário (`campo_<nome>`) ou do JSON (`campos`);
- corpo e pedidos, quando há modelo: da tabela `modelo_documento`;
- quem gerou: da **sessão** (`UsuarioLogado`), nunca do corpo da requisição;
- datas: do `Relogio` do domínio.

Slide: "De onde vem cada dado da peça — e um caso real".

## 3. Como o vencimento é calculado? E se cadastrarem um feriado depois?

A contagem é uma `ContagemPrazoStrategy`. Em dias úteis (`ContagemDiasUteis`), começa no dia
seguinte à intimação e só conta o dia que o `CalendarioForense` considera útil: não é fim de
semana, não é recesso (20/12 a 20/01) e não é feriado do foro. O vencimento é calculado **uma
vez**, no construtor do `Prazo`, e guardado como vencimento original. Feriado cadastrado
depois só vale para prazo novo; o mapeador não recalcula ao ler do banco
(`PrazoMapperTest.prazoIdaEVolta`). As regras são as do CPC (arts. 219, 220 e 224); nenhuma foi
criada por mim.

Slides: "Contagem do vencimento" e "A contagem no código".

## 4. Por que a varredura não manda o mesmo alerta duas vezes?

Porque o agregado guarda os níveis já emitidos (`prazo.alertas_emitidos`).
`Prazo.registrarAlerta(nivel)` devolve `false` se o nível já está lá, e o `MotorDePrazos` não
publica o evento. O alerta **escalona** (atenção → urgente → crítico → vence hoje → vencido),
mas cada marco sai uma vez. Se o vencimento muda (retomada, dilação), a régua recomeça.

Slide: "Régua de alertas".

## 5. O que é Clean Architecture aqui, na prática? O que impede regra no controller?

A dependência aponta para dentro: `presentation → application → domain`; `infrastructure`
implementa as portas. O domínio não importa Spring nem JPA. Na prática: o controller monta um
comando e chama uma interface (`PrazosUseCases`, `DocumentosUseCases`); o serviço de aplicação
orquestra e abre a transação; a regra está no agregado. Exemplo que eu corrigi: "só o
responsável ou o chefe encerram o prazo" estava no serviço e repetida no controller; hoje é
`Prazo.podeSerEncerradoPor`, e a tela só pergunta.

Slides: "Quatro camadas, uma regra" e "Exemplo 1".

## 6. O que você mudou na arquitetura? Não estava pronto?

A estrutura em camadas já existia. O que eu fiz foi procurar regra fora do lugar, duplicação e
funcionalidade incompleta: regras de permissão foram para os agregados; os campos das peças
passaram de três cópias para uma declaração (`CampoDaPeca`); o mapeador de 844 linhas foi
dividido; o controller do painel de 486 linhas virou dois; os casos de uso ganharam fatias; e a
apresentação deixou de importar uma classe de infraestrutura. Sem migração nova e sem mudar
URL ou corpo JSON.

Slides: "Como estava", "Como ficou" e "O que melhorou na arquitetura".

## 7. Como funciona o segredo de justiça? Qual foi a falha?

Em processo sigiloso, só lê a peça a OAB habilitada nela ou com acesso ativo ao processo; toda
leitura passa pelo `DocumentoProxy` e toda tentativa vai para `auditoria_acesso`. A falha: a
**geração** não conferia nada disso. Qualquer advogado gerava uma peça no processo sigiloso de
outro e, por ter gerado, entrava na lista de habilitados. Achei testando por HTTP na aplicação
no ar. Hoje `GerarDocumentoService` exige `PoliticaDeLeituraDosAutos.podeLerProcesso`; a recusa
é 403 e fica na auditoria como `GERACAO_NEGADA`.

Slide: "Segredo de justiça: quem gera, quem lê e quem altera".

## 8. Como você sabe que funciona? O que não foi testado?

Cinco níveis: domínio (sem Spring), mapeadores, HTTP com MockMvc, BDD em português e a
aplicação no ar. Esta revisão acrescentou 41 testes, e todos passam; a suíte inteira tem 384 testes,
13 de integração e 94 cenários (há 2 falhas conhecidas em audiências, de outro módulo, herdadas da
`main`). Um script confere 58 respostas reais. Não foi executado: o perfil de produção com PostgreSQL
(esta máquina não tem Docker; o que cobre é o `MigracaoFlywayTest`), a varredura
agendada em relógio real e o envio de e-mail, que é simulado.

Slides: "Como eu sei que funciona" e "O que não foi validado".

## Perguntas de reserva

- **Por que Template Method e não um arquivo de template?** Porque a ordem das seções é regra
  do domínio: `gerar()` é `final`. O modelo cadastrado (`GeradorPorModelo`) preenche só corpo e
  pedidos, então não consegue produzir peça fora do padrão.
- **E se o campo vier em branco?** Não é erro: a peça sai com a lacuna visível, "(fatos a
  preencher)". Lacuna aparente é melhor que lacuna silenciosa.
- **Protocolar a peça cumpre o prazo?** Não. São duas ações separadas do advogado; não há
  ligação automática. É uma limitação declarada.
- **Por que o paralelismo está dentro do `MotorDePrazos`?** É `java.util.concurrent`, não é
  framework, é injetado e é o trecho da Entrega 2. Avaliei mover e decidi não mexer.
- **Você usou IA?** Sim, e está declarado em [`docs/declaracao-uso-ia.md`](../declaracao-uso-ia.md).
