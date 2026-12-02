# language: pt
Funcionalidade: Geracao de documentos por template
  Para nao redigir peca repetitiva na mao
  Como advogado responsavel pelos autos
  Quero gerar peticao inicial, contestacao e procuracao a partir de template

  Contexto:
    Dado um processo "0001234-56.2026.8.17.0001" do cliente "Construtora Alfa Ltda." na comarca de "Recife"
    E o advogado responsavel "Ana Souza" com e-mail "ana@praxis.adv.br" e OAB "PE12345"

  Cenario: gerar peticao inicial com fatos e fundamentos informados
    Quando eu gero a peca "PETICAO_INICIAL" com os campos:
      | fatos       | inadimplemento contratual  |
      | fundamentos | art. 475 do Código Civil   |
    Entao a peca gerada deve conter "DOS FATOS"
    E a peca gerada deve conter "inadimplemento contratual"
    E a peca gerada deve conter "EXCELENTÍSSIMO SENHOR DOUTOR JUIZ DE DIREITO DA COMARCA DE RECIFE"
    E a peca gerada deve conter "OAB PE12345"
    E a peca deve ficar registrada nos autos do processo

  Cenario: procuracao nao se enderaca ao juizo
    Quando eu gero a peca "PROCURACAO" com os campos:
      | poderesEspeciais | receber citação e dar quitação |
    Entao a peca gerada deve conter "PROCURAÇÃO AD JUDICIA ET EXTRA"
    E a peca gerada deve conter "receber citação e dar quitação"
    E a peca gerada nao deve conter "EXCELENTÍSSIMO"

  Cenario: contestacao traz preliminares e merito
    Quando eu gero a peca "CONTESTACAO" com os campos:
      | preliminares | ilegitimidade passiva  |
      | merito       | ausencia de dano       |
    Entao a peca gerada deve conter "DAS PRELIMINARES"
    E a peca gerada deve conter "ilegitimidade passiva"
    E a peca gerada deve conter "DO MÉRITO"
    E a peca gerada deve conter "ausencia de dano"

  Cenario: peticao inicial leva o valor da causa e o pedido principal informados
    Quando eu gero a peca "PETICAO_INICIAL" com os campos:
      | fatos           | inadimplemento contratual    |
      | valorCausa      | R$ 50.000,00                 |
      | pedidoPrincipal | o pagamento do débito        |
    Entao a peca gerada deve conter "Dá-se à causa o valor de R$ 50.000,00."
    E a peca gerada deve conter "a procedência integral dos pedidos, com o pagamento do débito;"
    E a peca gerada deve conter "(fundamentos a preencher)"

  Cenario: cada peca compilada diz quais campos pede
    Entao a peca "PETICAO_INICIAL" deve pedir os campos "fatos, fundamentos, valorCausa, pedidoPrincipal"
    E a peca "CONTESTACAO" deve pedir os campos "preliminares, merito"
    E a peca "PROCURACAO" deve pedir os campos "qualificacaoOutorgante, poderesEspeciais"

  Cenario: geracao de peca avisa o advogado responsavel
    Quando eu gero a peca "PETICAO_INICIAL" com os campos:
      | fatos | inadimplemento contratual |
    Entao o advogado "ana@praxis.adv.br" deve ser notificado sobre documento gerado

  Cenario: documento em segredo de justica so e lido por quem esta habilitado
    Dado um processo em segredo de justica "0007654-32.2026.8.17.0002" do cliente "M. R. S." na comarca de "Olinda"
    E o advogado responsavel "Bruno Carvalho" com e-mail "bruno@praxis.adv.br" e OAB "PE54321"
    Quando eu gero a peca "PETICAO_INICIAL" com os campos:
      | fatos | materia de família |
    Entao a leitura da peca pela OAB "PE54321" deve ser permitida
    E a leitura da peca pela OAB "PE99999" deve ser negada

  Cenario: quem nao pode ler os autos sigilosos tambem nao gera peca neles
    Dado um processo em segredo de justica "0007654-32.2026.8.17.0002" do cliente "M. R. S." na comarca de "Olinda"
    E o advogado responsavel "Bruno Carvalho" com e-mail "bruno@praxis.adv.br" e OAB "PE54321"
    Quando a OAB "PE99999" tenta gerar a peca "PROCURACAO"
    Entao a geracao deve ser recusada por segredo de justica
    E nenhuma peca deve ficar registrada nos autos do processo
    E a tentativa de geracao deve constar na auditoria como negada

  Cenario: acesso ao processo concedido pelo chefe libera a geracao de peca
    Dado um processo em segredo de justica "0007654-32.2026.8.17.0002" do cliente "M. R. S." na comarca de "Olinda"
    E o advogado responsavel "Bruno Carvalho" com e-mail "bruno@praxis.adv.br" e OAB "PE54321"
    E a OAB "PE99999" recebeu acesso ao processo
    Quando a OAB "PE99999" tenta gerar a peca "PROCURACAO"
    Entao a peca gerada deve conter "PROCURAÇÃO AD JUDICIA ET EXTRA"
    E a leitura da peca pela OAB "PE99999" deve ser permitida
