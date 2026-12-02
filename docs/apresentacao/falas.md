# Roteiro de fala — slide a slide

As mesmas falas estão nas notas do apresentador do `.pptx`. Gerado por `fonte/montar.py`.

### 1. Praxis — motor de prazos e geração de peças

Vou apresentar a minha parte no Praxis: o motor de prazos processuais e a geração de peças. A ideia é mostrar não só o que cada uma faz, mas como funciona por dentro: de onde vem cada dado, por quais classes ele passa e onde termina gravado.

### 2. Sumário

São sete partes. Começo pelo contexto e pela arquitetura, entro no motor de prazos e na geração de peças, que são o centro da apresentação, e fecho com integração, testes e conclusão. No PDF, cada bloco é clicável, e o rodapé de todos os slides tem as mesmas abas.

## Parte 1 · Contextualização

### 3. O problema: escritório perde causa por prazo e tempo por retrabalho

O Praxis é um sistema de gestão para escritórios de advocacia. Ele nasceu de dois problemas bem concretos. O primeiro é o prazo perdido: a intimação chega, alguém precisa contar o prazo em dias úteis, considerar feriado e recesso, e avisar o responsável. Errar essa conta é preclusão. O segundo é a peça redigida do zero: petição, contestação e procuração têm estrutura fixa, e copiar peça antiga gera erro. As duas funcionalidades que eu desenvolvi atacam exatamente esses dois pontos.

### 4. Onde a minha parte se encaixa no sistema

Este é o mapa do sistema. Em azul escuro estão as duas funcionalidades que são minha responsabilidade. Elas não vivem sozinhas: o processo fornece o responsável, o cliente, a comarca e a marca de segredo de justiça; o cadastro de feriados alimenta o calendário; e os avisos saem pela cadeia de notificações. Do lado das peças, o controle de acesso diz quem pode ler autos sigilosos, e o fluxo de aprovação, que é de outro integrante, decide se o texto ainda pode mudar. Eu preservei essas integrações sem assumir o que é dos outros.

### 5. O que cada funcionalidade entrega

Em resumo, o motor de prazos abre o prazo a partir da intimação, conta o vencimento, acompanha o ciclo de vida, que inclui suspender, retomar, dilatar, cumprir, cancelar e reabrir, e roda uma varredura diária que emite alertas. A geração de peças produz petição inicial, contestação e procuração a partir de um esqueleto fixo, aceita modelos cadastrados pelo escritório, protege peça sigilosa e guarda todas as versões do texto.

### 6. De onde vêm os requisitos: histórias e critérios de aceitação

Os requisitos não foram inventados para esta apresentação. Eles estão no mapa de histórias do projeto, com critérios de aceitação objetivos. Para o motor de prazos são sete critérios; para a geração de peças, cinco. Todos estão automatizados em cenários BDD escritos em português, que exercitam os casos de uso reais contra o banco. Exportar em PDF ou DOCX aparece no mapa como Release 2, então ficou de fora de propósito.

## Parte 2 · Arquitetura do projeto

### 7. Quatro camadas, uma regra: a dependência aponta para dentro

A arquitetura é a limpa, em quatro camadas. A apresentação só traduz HTTP: recebe a requisição e chama um caso de uso. A aplicação orquestra e define as portas: o que entra e o que ela precisa do mundo externo. O domínio é Java puro e concentra as regras; nenhuma classe dele importa Spring ou JPA. A infraestrutura é a única que conhece tecnologia, e ela implementa as portas de saída. Quem instancia e liga as classes de domínio é a DominioConfig, na borda.

### 8. Onde está cada responsabilidade da minha fatia

Esta tabela é o mapa para quem nunca viu o código. Em cada camada, o pacote, as classes principais e o que elas fazem. Repare que, na aplicação e na infraestrutura, prazos e peças têm pacotes próprios: quem vai mexer em prazo sabe exatamente onde olhar.

### 9. DDD no código: os blocos táticos e a linguagem do advogado

No nível tático do DDD, a minha fatia tem três agregados: o Prazo, o DocumentoGerado e o ModeloDocumento. Cada um protege as próprias invariantes no construtor e nos métodos. Os objetos de valor são imutáveis e autovalidados. Regra que não pertence a um agregado só virou serviço de domínio ou política. E os nomes são os do advogado: intimação, prazo fatal, recesso forense, peça, endereçamento. O prazo referencia o processo por identidade, pelo número CNJ, e não por objeto: agregado pequeno, transação curta.

### 10. Padrões de projeto: cada um entrou por um problema real

Nenhum padrão foi encaixado depois para cumprir tabela. O Strategy existe porque a lei define dois regimes de contagem. O Composite, porque cada motivo de dia não útil é independente. O Template Method, porque a ordem das seções da peça é regra, não escolha. O Interpreter, porque o texto do modelo é uma pequena linguagem. Observer e Decorator tiram do domínio o conhecimento de e-mail e banco. E o Proxy garante que ninguém leia peça sigilosa sem passar pela checagem.

### 11. Como estava: a estrutura existia, mas havia regra fora do lugar

Quando fui revisar a minha parte, a estrutura em camadas já estava lá. O que eu procurei foi regra fora do lugar, duplicação e funcionalidade incompleta. Encontrei sete tipos de problema. O mais sério não era de organização: era de comportamento. A tela de geração repetia os campos das peças em três lugares e, por isso mesmo, esquecia três deles; e uma advogada sem acesso conseguia gerar peça em processo sigiloso.

### 12. Como ficou: antes × depois

Este é o resumo da refatoração. A regra de quem encerra o prazo, de quando a peça aceita edição e de quem pode excluir rascunho foram para os agregados. Os campos da peça passaram a ser declarados uma vez, pelo próprio gerador. O painel deixou de importar classe de infraestrutura. O mapeador e o controller grandes foram divididos por assunto, e os casos de uso ganharam pacote por fatia. As URLs e os contratos ficaram os mesmos.

### 13. A nova organização dos pacotes

Em termos de pastas, a mudança é esta. Na aplicação, os casos de uso de prazo e de peça saíram da pasta comum para dois pacotes, espelhando o que o domínio já fazia. Na infraestrutura, cada um ganhou o seu tradutor para o JPA. Na apresentação, o controller do painel virou dois. E no domínio entraram dois tipos novos: o CampoDaPeca e o MuralDeAvisos. Não foi reorganização por estética: cada movimento resolve um dos problemas do slide anterior.

### 14. Exemplo 1: a regra de quem encerra o prazo voltou para o agregado

Um exemplo concreto. Cancelar e reabrir um prazo só pode ser feito pelo responsável ou pelo chefe. Antes, essa regra estava no serviço de aplicação, e o controller repetia a mesma conta para decidir se mostrava o botão. Agora a pergunta e a exigência são métodos do agregado Prazo. O serviço só garante que há alguém agindo, e a ficha recebe a resposta pronta. Uma regra, um lugar, testável sem subir o Spring.

### 15. Exemplo 2: os campos da peça, de três cópias para uma declaração

O segundo exemplo é o que mais mudou na tela. Os nomes dos campos de cada peça estavam escritos em três lugares: no HTML, nos parâmetros do controller e num mapa usado na regeneração. E as três cópias estavam incompletas: o gerador da petição lê quatro campos, a tela oferecia dois. Agora cada gerador declara os seus campos, com rótulo, orientação e o texto padrão. A tela, a API e a regeneração leem dessa declaração. Peça nova com campo novo aparece na tela sem tocar no controller.

### 16. Como as camadas conversam: uma requisição de ponta a ponta

Para fechar a arquitetura, o caminho completo de uma requisição: abrir um prazo. O navegador envia o formulário; o controller só monta o comando; a porta de entrada é uma interface; o serviço de aplicação abre a transação, carrega o processo e pede ao domínio que calcule; o domínio devolve o prazo com o vencimento; e o adaptador, com o mapeador, grava nas tabelas. Esse mesmo desenho se repete em todas as funcionalidades que eu vou mostrar agora.

## Parte 3 · Motor de prazos

### 17. Motor de prazos: o que ele faz, função por função

Entrando no motor de prazos. Ele tem seis funções, e eu vou passar por cada uma. A contagem do vencimento, que é a regra legal. A abertura do prazo, que é o fluxo de entrada. O ciclo de vida, com suspensão, retomada e dilação. A varredura, que emite os alertas. A agenda e a ficha, que é o que o advogado vê. E a persistência. No PDF, cada bloco leva ao slide que detalha a função.

### 18. O modelo de domínio do prazo

Este é o desenho das classes. No centro, o agregado Prazo: ele guarda a intimação, os dias, o regime, o vencimento original e o vigente, as suspensões e os alertas já emitidos. Ele não sabe contar dias: recebe uma estratégia de contagem. As estratégias consultam o calendário forense, que por sua vez combina regras independentes de dia não útil. O motor escolhe a estratégia pelo regime, pergunta o nível de alerta à política e publica o evento.

### 19. Contagem do vencimento: a regra e um caso real

A contagem em dias úteis começa no dia seguinte à intimação e só conta dia útil. O que não é dia útil vem de três regras independentes: fim de semana, recesso forense de 20 de dezembro a 20 de janeiro, e os feriados cadastrados para o foro do escritório. À direita, um prazo que eu abri de verdade no sistema: intimação em 27 de novembro, 15 dias úteis. Contam os dias em verde; 8 de dezembro é feriado em Recife; e do dia 20 em diante é recesso. O décimo quinto dia só chega em 21 de janeiro. Depois de calculado, o vencimento original é congelado: cadastrar um feriado depois não move prazo já lançado.

### 20. A contagem no código: Strategy, Composite e o vencimento congelado

Em código, a contagem em dias úteis é este laço: avança um dia por vez e só conta se o dia for útil no calendário e o prazo não estiver suspenso nele. O calendário não tem lista de feriados: ele pergunta a cada regra se ela suspende o expediente. E o construtor do Prazo chama a estratégia uma única vez e guarda o resultado como vencimento original. É por isso que, na reconstituição a partir do banco, o vencimento não é recalculado.

### 21. Abrir prazo: do formulário à tabela

Abrir um prazo começa na ficha do processo. O advogado informa a descrição, a data da intimação, a quantidade de dias, o regime e se é fatal. Repare na origem de cada dado: o responsável pelo prazo não vem do formulário, vem do processo. Quem abriu vem da sessão. A data de hoje vem do relógio do domínio. O serviço grava o prazo e, na mesma transação, o primeiro evento da trilha, a abertura. A tela devolve o vencimento calculado para o advogado conferir na hora.

### 22. Ciclo de vida: quatro situações e as regras de cada transição

Depois de aberto, o prazo tem quatro situações. Em aberto é a única que corre e entra na varredura. Suspenso está congelado e guarda o saldo. Cumprido e cancelado são encerramentos, e os dois admitem reabertura justificada. Cada seta tem regra. Suspender exige motivo e não pode ser no futuro. Dilatar só cabe antes do vencimento, pelo artigo 139. Prazo suspenso não pode ser cumprido, pelo artigo 314. E cancelar ou reabrir é só do responsável ou do chefe. Todas essas regras estão dentro do agregado.

### 23. Suspender, retomar e dilatar: o que acontece com o vencimento

Voltando ao prazo real. Ele vencia em 21 de janeiro. Eu suspendi a partir de 1º de dezembro: o saldo congelado era de 14 dias úteis. Retomei no dia 2: o sistema reconta desde a intimação, pulando o dia suspenso, e o vencimento vai para 22 de janeiro. Isso restitui exatamente o saldo, como manda o artigo 221. Depois dilatei em 2 dias: 26 de janeiro. O vencimento original continua na ficha, e cada fato está na trilha, com autor e com o vencimento de antes e de depois. Essa trilha só cresce: nada é alterado nem apagado.

### 24. Varredura: quem dispara, o que avalia e o que grava

A varredura é o coração do motor. Três coisas podem dispará-la: o agendador, todo dia útil às sete da manhã; o botão do painel; ou a API. As três chamam o mesmo caso de uso, então o comportamento não depende de quem aciona. O serviço carrega só os prazos em aberto e entrega ao motor. O motor calcula os dias restantes, pergunta o nível à política e marca o nível no prazo. O evento vai ao observador, que monta a notificação e a entrega pela cadeia de decoradores: painel, e-mail pelo outbox, e trilha em banco. No fim, tudo é gravado numa transação só, inclusive a própria execução, mesmo quando não há alerta.

### 25. Régua de alertas: escalona e nunca repete o mesmo aviso

A régua tem cinco marcos, medidos em dias contáveis restantes: atenção com cinco, urgente com três, crítico com um, vence hoje com zero, e vencido depois da data. Vale sempre o mais severo aplicável. O ponto mais importante é a idempotência: cada marco é emitido uma única vez por prazo. O agregado guarda os níveis já alertados; se o nível já está lá, registrar alerta devolve falso e o motor não avisa de novo. Por isso rodar a varredura duas vezes no mesmo dia não gera notificação repetida. E, na política padrão, só prazo fatal alerta.

### 26. Agenda e painel do dia: o que o advogado vê

Esta é a tela depois de uma varredura com data simulada. A mensagem diz quantos prazos foram avaliados e quantos alertas saíram. Os cartões do topo resumem o dia. À direita aparecem os avisos que o motor acabou de emitir e as últimas execuções da varredura. Dois detalhes de arquitetura: o que é crítico e o que é meu não é conta feita na tela, é pergunta feita ao item da agenda. E a data de hoje vem do mesmo relógio que o motor usa.

### 27. Onde os dados do prazo ficam: quatro tabelas

Na persistência são quatro tabelas. A tabela prazo guarda o agregado, inclusive os dois vencimentos e os níveis já alertados. As suspensões ficam numa tabela filha. A trilha de eventos só acrescenta: o adaptador recusa regravar evento. E cada execução da varredura fica registrada. O domínio não vê nada disso: quem traduz o agregado para a entidade JPA é o PrazoMapper, que agora é só de prazos.

### 28. Quando algo dá errado: a recusa vem do domínio e vira mensagem

Sobre erros. A regra é: quem recusa é o domínio, e a recusa nunca vira erro 500. Dado inválido é quatrocentos. Operação que não cabe no estado atual, como cumprir um prazo suspenso, é quatrocentos e nove. Coisa que não existe é quatrocentos e quatro. Na API, um tradutor central devolve sempre o mesmo formato, com o campo erro. Nas telas, a recusa aparece como mensagem na página, depois de um redirect. Os exemplos à direita são respostas reais do sistema.

## Parte 4 · Geração de documentos e peças

### 29. Geração de peças: o que ela faz, função por função

Agora a segunda funcionalidade: a geração de peças. Também são seis funções. Montar o texto, que é o Template Method. Os campos que cada peça pede. Os modelos que o chefe cadastra. O fluxo de gerar e registrar, que é o centro desta parte. O segredo de justiça, na leitura e na geração. E o texto versionado. Uma coisa para guardar desde já: a peça é texto puro. Ela nasce em memória, fica no banco e sai como arquivo de texto. Não existe PDF, não existe DOCX e não existe arquivo em disco.

### 30. A peça em quatro momentos: gerar, guardar, registrar e recuperar

Antes do fluxo, a pergunta que mais confunde: onde a peça é gerada e onde ela fica. São quatro momentos diferentes. Primeiro, a geração do conteúdo: o gerador devolve uma String, em memória, dentro da transação do caso de uso. Segundo, o armazenamento: esse texto vai para a coluna conteúdo da tabela documento, e uma cópia inteira vai para a tabela de versões. Não há arquivo em disco. Terceiro, o registro: a linha da tabela documento guarda o processo, o tipo, quem gerou, o sigilo, o estado, o modelo e os campos usados. Quarto, a recuperação: pela tela ou por download, sempre passando pelo Proxy. O nome do arquivo só existe na hora do download.

### 31. Montar o texto: o esqueleto é regra do domínio (Template Method)

Como o texto é montado. Toda peça tem o mesmo esqueleto: cabeçalho, endereçamento, qualificação, corpo, pedidos e assinatura. Esse esqueleto é o método gerar, que é final: nenhuma peça consegue mudar a ordem. Corpo e pedidos são abstratos, então toda peça é obrigada a escrevê-los. Os outros passos têm um texto padrão, que a peça pode trocar. A tabela mostra quem escreve o quê. A procuração, por exemplo, troca o endereçamento, porque procuração não se dirige ao juiz. E o modelo cadastrado é só mais uma subclasse: ele lê o corpo e os pedidos do cadastro.

### 32. Campos de cada peça: declarados no gerador, a tela nasce deles

Cada peça pede campos diferentes. A petição inicial pede fatos, fundamentos, valor da causa e pedido principal. A contestação, preliminares e mérito. A procuração, a qualificação do outorgante e os poderes especiais. Esses campos são declarados no próprio gerador, e a tela da esquerda é montada a partir dessa declaração: troque o tipo de peça e os campos mudam. Se o advogado deixa um campo em branco, isso não é erro: a peça sai com a lacuna visível, entre parênteses, a preencher. É melhor uma lacuna que se vê do que uma que passa despercebida.

### 33. Modelos cadastrados: a linguagem {{campo}} (Interpreter)

Além das três peças que vêm no código, o chefe pode cadastrar modelos. O modelo é um texto com marcadores entre chaves duplas. Na construção, o texto é analisado uma única vez e vira uma lista de termos: literais e referências a campo. Para gerar, cada termo devolve o seu texto. Cinco nomes são reservados e vêm sempre dos autos: processo, cliente, comarca, advogado e OAB. Qualquer outro nome vira um campo pedido na tela, como na captura de baixo. E repare: o modelo define só corpo e pedidos. O esqueleto continua sendo o do Template Method, então modelo cadastrado não consegue produzir peça fora do padrão.

### 34. Gerar uma peça: do clique à tabela (diagrama de sequência)

Este é o fluxo completo, em sequência. A advogada envia o formulário. O controller não decide nada: monta o comando, e a OAB e o nome vêm da sessão, nunca do formulário. O serviço carrega o processo e pergunta à política de leitura se essa OAB pode ler os autos. Se o processo é sigiloso e ela não pode, a geração para aqui, com acesso negado, e só a tentativa fica na auditoria. Se pode, o serviço escolhe o gerador, que devolve o texto. Aí vêm as duas gravações: a peça na tabela documento e a versão um na tabela de versões. Por fim o observador avisa o responsável. Tudo isso é uma transação só.

### 35. De onde vem cada dado da peça — e um caso real

Agora a origem de cada dado, que é o que mais interessa numa pergunta de banca. O número do processo, o cliente e a comarca vêm do processo, lido no banco. Quem assina a peça é o advogado responsável pelo processo. O sigilo é herdado do processo. Os campos livres vêm do formulário. O corpo e os pedidos, quando há modelo, vêm da tabela de modelos. E quem gerou vem da sessão: nada que identifica o autor vem do formulário. À direita, o caso real que eu executei: a Ana gerou uma petição inicial no processo da Construtora Alfa. Entraram os dados dos autos e quatro campos; saíram uma linha em documento, uma em versão, um aviso e um arquivo para download.

### 36. O resultado: a peça na tela e o arquivo baixado

Este é o resultado na tela, captura real. A mensagem confirma: peça número dois gerada como rascunho. O texto segue o esqueleto: o cabeçalho com o número do processo, o endereçamento ao juiz da comarca, a qualificação com o cliente, os fatos e o direito que a Ana digitou, o valor da causa, os pedidos e a assinatura com o nome e a OAB dela. À direita, de onde veio cada trecho. E embaixo, a resposta real do download: o tipo de conteúdo é texto puro com charset UTF-8, e o nome do arquivo vem do método nomeArquivo do agregado. Antes desta revisão o charset não era declarado, e um cliente HTTP podia mostrar os acentos trocados.

### 37. O caso de uso no código: GerarDocumentoService.executar

Este é o método que orquestra a geração, quase inteiro. Sete passos, na ordem em que aparecem. Carrega o processo. Exige a leitura dos autos, que é a checagem de sigilo que eu acrescentei. Escolhe o gerador: modelo cadastrado tem precedência sobre a peça compilada. Gera o texto. Monta as OABs habilitadas: o responsável e quem gerou. Salva a peça. Registra a versão um. E notifica. Repare no que não está aqui: não há regra de texto, que é do domínio; não há SQL, que é do adaptador; e não há HTTP. O serviço só coordena. O tipo da peça vem do gerador, não do comando: quem usa modelo produz a peça que o modelo declara.

### 38. Segredo de justiça: quem gera, quem lê e quem altera

O segredo de justiça é a regra mais sensível desta parte. Ela vale em três momentos. Na geração: em processo sigiloso, só gera quem pode ler os autos, que é o responsável ou quem recebeu acesso do chefe. Na leitura: toda leitura passa pelo Proxy, e toda tentativa, permitida ou negada, vai para a auditoria. E na alteração: quem não pode ler não pode editar, regenerar, restaurar nem excluir. A checagem na geração foi a falha mais séria que eu encontrei: antes, qualquer advogado gerava uma peça num processo sigiloso e, por ter gerado, entrava na lista de habilitados. Era um atalho para se habilitar sem passar pelo chefe. As capturas mostram a recusa na tela e na auditoria.

### 39. Texto versionado: cada mudança grava a peça inteira

Depois de gerada, a peça pode mudar, e nada se perde. Editar grava uma versão nova. Regenerar chama o mesmo gerador com os campos corrigidos: quem corrige só o valor da causa não redigita o resto. Restaurar não volta no tempo: copia o texto antigo como uma versão nova, então o histórico só cresce. E comparar mostra a diferença linha a linha. Na captura, a mesma peça de antes: versão um da geração, versão dois de uma edição e versão três de uma regeneração que trocou o valor da causa. Quem decide se o texto ainda pode mudar é o estado da peça: rascunho e rejeitada podem; em revisão, aprovada e protocolada não.

### 40. Onde os dados da peça ficam: quatro tabelas

Na persistência, quatro tabelas. A tabela documento guarda a peça e o texto atual. A tabela de versões guarda o texto inteiro de cada versão. A tabela de modelos guarda o corpo e os pedidos com os marcadores. E a auditoria de acesso guarda as leituras, a exclusão de rascunho e a geração negada. Três colunas da tabela documento guardam estruturas em texto: as OABs habilitadas, o histórico de aprovação e os campos usados na geração. O formato dessas três colunas está num lugar só, o DocumentoMapper, com teste de ida e volta. Eu não criei nenhuma migração: o banco é o mesmo de antes.

### 41. Quando a geração falha: o que o usuário vê e o que fica gravado

Para fechar a geração: o que acontece quando dá errado. Processo que não existe é quatrocentos e quatro. Pedido sem tipo e sem modelo é quatrocentos, com uma mensagem que diz o que fazer; antes desta revisão a mensagem era a peça null não tem gerador. Modelo que não existe é quatrocentos e quatro. Processo sigiloso sem acesso é quatrocentos e três. Em nenhum desses casos fica peça gravada, porque a transação é uma só. A única coisa que fica é o registro da geração negada na auditoria, que roda numa transação própria justamente para sobreviver à recusa. E campo em branco não é falha: a peça sai com a lacuna visível.

## Parte 5 · Integração e fluxo de dados

### 42. Como a minha parte conversa com o resto do sistema

Agora a integração. No centro, as duas funcionalidades. À esquerda, o que elas consomem dos outros módulos. Do cadastro de processos vêm o responsável, o cliente, a comarca e o sigilo. Do cadastro de feriados vêm os dias sem expediente. Do controle de acesso vêm a checagem de acesso ao processo e a auditoria. E o fluxo de aprovação decide se o texto da peça ainda pode mudar. À direita, o que elas publicam e quem as consome: os eventos vão para as notificações, que alimentam o painel e a fila de e-mail; a ficha do processo lista prazos e peças; e a administração enxerga tudo. Toda seta desta figura é uma interface: nenhum módulo importa classe concreta do outro.

### 43. Fluxo de dados 1: da intimação ao aviso no painel

O primeiro fluxo de dados, de ponta a ponta, lido em colunas. Em cada etapa: de onde o dado vem, quem processa e para onde ele vai. Primeiro o advogado abre o prazo: o formulário e o processo entram, o vencimento é calculado, e saem uma linha em prazo e o primeiro evento da trilha. Depois a varredura lê os prazos em aberto, o motor decide o nível de alerta e grava o que foi emitido. O alerta vira um evento de domínio, que o observador transforma em notificação, entregue ao painel, à fila de e-mail e à trilha. Por fim o advogado vê o prazo na agenda e o cumpre, e o prazo sai da varredura.

### 44. Fluxo de dados 2: da geração da peça ao download

O segundo fluxo é o da peça. Na geração entram o processo, os campos do formulário, o modelo se houver, e a identidade da sessão; saem a peça em rascunho, a versão um e o aviso. No ajuste do texto entra o texto novo ou os campos corrigidos, e sai uma versão nova. A terceira etapa é o fluxo de aprovação, que é de outro integrante: ele muda o estado e o histórico, e é esse estado que trava o texto a partir da revisão. A quarta é a leitura, sempre pelo Proxy, com uma linha de auditoria por tentativa. Uma observação honesta: protocolar a peça e cumprir o prazo são duas ações separadas do advogado. O sistema não liga uma à outra automaticamente.

## Parte 6 · Testes e validação

### 45. Como eu sei que funciona: cinco níveis de verificação

Como eu sei que funciona. São cinco níveis. No domínio, os testes rodam sem Spring e provam as regras: contagem, ciclo de vida, régua, o esqueleto da peça, o interpretador e o sigilo. Na infraestrutura, os mapeadores: o que vai para o banco volta igual. No nível HTTP, o contrato das telas e da API, inclusive os erros. No BDD, os critérios de aceitação escritos em português. E por último a aplicação de verdade no ar, com login, sessão e banco. Esta revisão acrescentou 41 testes, e todos passam. A suíte inteira do projeto tem 384; duas falhas são de audiências, de outro módulo, e já estavam na main quando eu integrei.

### 46. Rastreabilidade: requisito → implementação → teste (motor de prazos)

Esta é a matriz de rastreabilidade do motor de prazos. Cada linha é um critério de aceitação da história de usuário. A coluna do meio diz onde ele está implementado, e a da direita, qual teste o prova. Os sete critérios da história estão cobertos por cenário BDD e por teste de domínio. As duas últimas linhas cobrem o que a história não detalha mas o código tem: o ciclo de vida e a persistência.

### 47. Rastreabilidade: requisito → implementação → teste (geração de peças)

A mesma matriz para a geração de peças. Os cinco critérios da história estão nas primeiras linhas. As demais são o que esta revisão acrescentou ou consolidou: o sigilo na geração, os campos de cada peça, os modelos cadastrados, o texto versionado e a persistência. Em negrito, os testes novos.

### 48. Ponta a ponta: 58 verificações na aplicação no ar

Além dos testes automáticos, eu validei a aplicação de verdade, no ar. Um script faz login como advogada, como outro advogado e como chefe, e confere 58 respostas reais por HTTP. São cinco blocos: o motor de prazos, a geração de peças, o sigilo na geração, o texto versionado e as telas. À direita, um trecho do log real. Esse script não sobe nada sozinho: ele usa a aplicação que já está rodando, então qualquer pessoa do grupo consegue repetir. Foi num teste desses, e não num teste de unidade, que apareceu a falha de sigilo na geração.

### 49. O que a validação encontrou — e o teste que impede a volta

A validação serviu para achar defeito, não só para confirmar o que funcionava. Foram catorze. O mais sério é o primeiro: a geração em processo sigiloso. Os outros vão de funcionalidade incompleta, como os campos que faltavam na tela, a detalhes que um professor percebe, como peça jurídica com palavra sem acento. A coluna da direita é o que importa: quase todo problema ganhou um teste automatizado, então ele não volta sem alguém ver. E um dos achados foi nos próprios testes: havia verificação que nunca falhava, porque procurava um texto que a peça nunca teve.

### 50. O que não foi validado e o que eu decidi não mexer

Tão importante quanto o que foi testado é dizer o que não foi. O perfil de produção, com PostgreSQL, não rodou nesta máquina, que não tem Docker; o que cobre esse perfil é o teste de migração. A varredura agendada das sete da manhã não foi esperada em relógio real: ela chama o mesmo caso de uso da varredura manual. O e-mail é simulado. E a peça é só texto: PDF e DOCX estão fora do escopo. À direita, o que eu vi, avaliei e decidi não mudar, com o motivo. A regra foi: só mexer onde havia um problema concreto, e sem quebrar o que os outros integrantes usam.

## Parte 7 · Conclusão

### 51. O que foi entregue: completado, corrigido e reorganizado

Para concluir, o que foi entregue, em três grupos. Completado: a tela de geração ganhou os campos que o gerador já usava e ela não oferecia, e a API passou a publicar esses campos. Corrigido: o sigilo na geração, a ortografia das peças, o charset do download, o painel e as mensagens de erro. Reorganizado: as regras de permissão voltaram para os agregados, os campos das peças têm uma declaração só, e os mapeadores, os casos de uso e os controllers do painel foram separados por assunto. Tudo isso sem migração nova e sem mudar uma URL ou um corpo JSON que já existia.

### 52. O que melhorou na arquitetura — e como continuar a partir daqui

O que melhorou, em números. O mapeador geral tinha 844 linhas e traduzia todos os agregados; agora tem 515, e prazo e peça têm o seu próprio. O controller do painel tinha 486 linhas e três assuntos; virou dois. Os casos de uso estavam soltos num pacote só. E as regras que estavam duplicadas têm um dono. À direita, o que isso facilita. Uma peça nova é uma subclasse, e a tela passa a oferecer os campos dela sem ninguém tocar no controller. Uma regra nova de dia não útil é uma classe. E o próximo passo natural, exportar a peça em PDF, é um adaptador a mais: o domínio não muda.

### 53. Roteiro da demonstração: oito passos, com plano B

Este é o roteiro da demonstração ao vivo, em oito passos, na ordem em que as coisas acontecem para o advogado. Abrir um prazo e ver o vencimento calculado. Suspender, retomar e dilatar, e mostrar a trilha. Simular uma data e rodar a varredura duas vezes, para mostrar que o alerta não repete. Gerar uma petição e baixar o arquivo. Regenerar com outro valor da causa e comparar as versões. Tentar gerar no processo sigiloso e ser barrada. E entrar como chefe para ver a tentativa na auditoria. Se a aplicação não subir, cada passo tem a captura real num slide: é só clicar em ver a captura.

### 54. Perguntas: onde está cada resposta

Obrigado. Para as perguntas, este slide é um mapa: cada pergunta provável leva ao slide que responde, com o código e a evidência. A documentação técnica, o relatório de validação e a declaração de uso de inteligência artificial estão no repositório, nos links de baixo.
